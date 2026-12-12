"""EventoSismico y la lista de prioridad de inspección (IDEA.md §5 y §6)."""

from typing import Annotated, Literal

from pydantic import Field, model_validator

from .comunes import (
    CaidaPct,
    FechaUTC,
    FrecuenciaHz,
    Identificador,
    IncertidumbreHz,
    Modelo,
    Texto,
    TipoUso,
    UPct,
)
from .estado import TextoEstado


class EventoNuevo(Modelo):
    """Cuerpo de `POST /api/eventos`."""

    nombre: Texto


class EventoSismico(EventoNuevo):
    id: Identificador
    iniciado_en: FechaUTC
    cerrado_en: FechaUTC | None = None  # null mientras está abierto

    @model_validator(mode="after")
    def _cierre_posterior(self):
        if self.cerrado_en is not None and self.cerrado_en < self.iniciado_en:
            raise ValueError("cerrado_en no puede ser anterior a iniciado_en")
        return self


class RenglonPrioridad(Modelo):
    """Un edificio en el orden de inspección: solo rojo o amarillo."""

    prioridad: Annotated[int, Field(ge=1)]  # 1 = revisar primero
    edificio_id: Identificador
    nombre: Texto
    tipo_uso: TipoUso
    demo_data: bool = False
    color: Literal["rojo", "amarillo"]
    texto: TextoEstado
    caida_pct: CaidaPct
    u_pct: UPct
    f_base_hz: FrecuenciaHz
    incertidumbre_base_hz: IncertidumbreHz
    f_actual_hz: FrecuenciaHz
    incertidumbre_actual_hz: IncertidumbreHz


class EdificioSinMedir(Modelo):
    """Edificio sin medición aceptada dentro del evento: «sin medir después del sismo»."""

    edificio_id: Identificador
    nombre: Texto
    tipo_uso: TipoUso
    demo_data: bool = False


class Prioridad(Modelo):
    """`GET /api/eventos/{id}/prioridad`."""

    evento_id: Identificador
    orden: list[RenglonPrioridad] = Field(default_factory=list)
    sin_medir: list[EdificioSinMedir] = Field(default_factory=list)
