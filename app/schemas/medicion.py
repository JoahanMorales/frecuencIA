"""Medicion: el resultado de tomar un pulso (IDEA.md §5 y §6)."""

from typing import Annotated, Literal

from pydantic import Field, model_validator

from .comunes import (
    FechaUTC,
    FrecuenciaHz,
    Identificador,
    IncertidumbreHz,
    Modelo,
    Origen,
    Texto,
)

DecisionCamara = Literal["quieta", "compensada", "anulada"]


class PorPiso(Modelo):
    """Resultado de un piso: su serie relativa al piso de abajo."""

    piso: Annotated[int, Field(ge=1)]
    f_hz: FrecuenciaHz | None = None
    amplitud_px: Annotated[float, Field(ge=0)] | None = None


class Espectro(Modelo):
    """Espectro de potencia normalizado, antes y después de compensar la cámara."""

    frecuencias_hz: list[Annotated[float, Field(ge=0)]]
    cruda: list[Annotated[float, Field(ge=0)]]
    compensada: list[Annotated[float, Field(ge=0)]]

    @model_validator(mode="after")
    def _mismo_largo(self):
        if not (len(self.frecuencias_hz) == len(self.cruda) == len(self.compensada)):
            raise ValueError(
                "frecuencias_hz, cruda y compensada deben tener el mismo largo"
            )
        return self


class Camara(Modelo):
    """Veredicto de la cámara: cuánto se movió y qué decidió el motor (PU-035).

    `quieta`: no se corrigió nada. `compensada`: se restó su movimiento. `anulada`: no se
    pudo separar de la torre; la medición va rechazada y sin frecuencia.
    """

    movimiento_px: Annotated[float, Field(ge=0)]  # RMS horizontal de las referencias
    rotacion_grados: Annotated[float, Field(ge=0)]  # pico
    residuo_px: Annotated[float, Field(ge=0)]  # lo que queda en las referencias tras compensar
    f_camara_hz: FrecuenciaHz | None = None  # pico del movimiento de la cámara; null si no hay
    decision: DecisionCamara
    explicacion: Texto


class MedicionEntrada(Modelo):
    """Cuerpo de `POST /api/mediciones`: lo que envía un nodo. Solo números, nunca imágenes.

    `id` y `evento_id` los asigna el servidor; si llegan en el cuerpo se ignoran.
    """

    edificio_id: Identificador
    tomada_en: FechaUTC
    origen: Origen
    demo_data: bool = False
    fps_real: Annotated[float, Field(gt=0)]
    jitter_ms: Annotated[float, Field(ge=0)]
    duracion_s: Annotated[float, Field(gt=0)]
    golpes_validos: Annotated[int, Field(ge=0)]
    f0_hz: FrecuenciaHz | None = None
    incertidumbre_hz: IncertidumbreHz | None = None  # 1 sigma entre golpes
    calidad: Annotated[float, Field(ge=0, le=1)] | None = None
    aceptada: bool
    motivo_rechazo: str | None = None
    f0_cruda_hz: FrecuenciaHz | None = None
    por_piso: list[PorPiso] = Field(default_factory=list)
    espectro: Espectro | None = None
    # Opcional: las mediciones anteriores a PU-035 no lo traen y siguen siendo válidas.
    camara: Camara | None = None

    @model_validator(mode="after")
    def _coherencia(self):
        if self.origen == "sintetico" and not self.demo_data:
            raise ValueError("una medición con origen sintetico exige demo_data: true")
        if self.aceptada:
            if self.motivo_rechazo is not None:
                raise ValueError("una medición aceptada no lleva motivo_rechazo")
            faltan = [
                campo
                for campo in ("f0_hz", "incertidumbre_hz", "calidad")
                if getattr(self, campo) is None
            ]
            if faltan:
                raise ValueError(f"una medición aceptada exige {', '.join(faltan)}")
        elif not self.motivo_rechazo:
            raise ValueError(
                "una medición no aceptada exige motivo_rechazo, en español"
            )
        anulada = self.camara is not None and self.camara.decision == "anulada"
        if anulada and (self.aceptada or self.f0_hz is not None):
            raise ValueError(
                "una medición anulada por la cámara no se acepta ni entrega f0_hz"
            )
        return self


class Medicion(MedicionEntrada):
    """Medicion guardada, como la devuelve la API."""

    id: Identificador
    evento_id: Identificador | None = None  # lo asigna el servidor: el evento abierto
