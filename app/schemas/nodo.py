"""Nodo local (`/api/nodo/…`) y su progreso por SSE (IDEA.md §4 pasos 0 y 2, §6)."""

from typing import Annotated, Literal

from pydantic import Field

from .comunes import FechaUTC, Identificador, Modelo
from .zonas import Zonas


class NodoEstado(Modelo):
    """`GET /api/nodo/estado`: si la cámara, la luz y los cuadros por segundo alcanzan."""

    camara_disponible: bool
    fuente: Literal["camara", "archivo"]  # `archivo` con FUENTE_ARCHIVO (plan B)
    grabada_en: FechaUTC | None = None  # solo con fuente archivo, si el archivo lo trae
    ancho_px: Annotated[int, Field(gt=0)] | None = None
    alto_px: Annotated[int, Field(gt=0)] | None = None
    fps_real: Annotated[float, Field(gt=0)] | None = None  # null: no medido todavía
    fps_suficiente: bool | None = None  # fps_real >= 25
    luz_suficiente: bool | None = None
    zonas: Zonas | None = None  # null: aún no se marcan
    midiendo: bool
    edificio_id: Identificador | None = None  # el de la medición en curso
    avisos: list[str] = Field(default_factory=list)  # en español, para el operador
    ultimo_error: str | None = None  # por qué no terminó la última medición, si falló


class NodoMedir(Modelo):
    """Cuerpo de `POST /api/nodo/medir`."""

    edificio_id: Identificador
    duracion_s: Annotated[float, Field(gt=0, le=120)] = 20
    como_linea_base: bool = False


class NodoMedirRespuesta(NodoMedir):
    """Respuesta inmediata (202): la medición corre en segundo plano."""

    midiendo: Literal[True] = True
    iniciada_en: FechaUTC


class NodoProgreso(Modelo):
    """Evento SSE `nodo_progreso`, varias veces por segundo durante una medición."""

    t_s: Annotated[float, Field(ge=0)]  # tiempo desde el inicio de la medición
    por_piso_px: list[
        float
    ]  # desplazamiento horizontal relativo y compensado, piso 1 primero
    cruda_px: float  # desplazamiento horizontal sin compensar del piso más alto
    golpes_detectados: Annotated[int, Field(ge=0)]
    restante_s: Annotated[float, Field(ge=0)]
