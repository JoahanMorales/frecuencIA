"""Referencia: frecuencia medida con otro instrumento, para validar la cámara (IDEA.md §5)."""

from typing import Annotated

from pydantic import Field, model_validator

from .comunes import FechaUTC, FrecuenciaHz, Identificador, Modelo, Texto


class ReferenciaNueva(Modelo):
    """Cuerpo de `POST /api/edificios/{id}/referencias`.

    Lleva `f0_hz` o `csv_texto` (el CSV de aceleración como texto, con columnas de
    tiempo y aceleración, como lo exporta phyphox), exactamente uno de los dos.
    """

    instrumento: Texto
    f0_hz: FrecuenciaHz | None = None
    csv_texto: Texto | None = None
    tomada_en: FechaUTC | None = None  # si falta, el servidor pone la hora de recepción
    medicion_id: Identificador | None = (
        None  # si falta, el servidor busca la más cercana
    )

    @model_validator(mode="after")
    def _uno_de_dos(self):
        if (self.f0_hz is None) == (self.csv_texto is None):
            raise ValueError("envía f0_hz o csv_texto, exactamente uno de los dos")
        return self


class Referencia(Modelo):
    id: Identificador
    edificio_id: Identificador
    instrumento: Texto
    f0_hz: FrecuenciaHz
    tomada_en: FechaUTC
    medicion_id: Identificador | None = (
        None  # contra cuál medición por cámara se compara
    )


class ReferenciaComparada(Referencia):
    """`GET /api/edificios/{id}/referencias`: la referencia junto a la medición por cámara.

    Sin medición cercana (más de 10 min), los tres campos de comparación son null: «no medido».
    """

    f0_camara_hz: FrecuenciaHz | None = None
    diferencia_hz: float | None = None  # cámara menos referencia, con signo
    diferencia_pct: Annotated[float, Field(ge=0)] | None = (
        None  # 100·|diferencia_hz|/f0_hz
    )

    @model_validator(mode="after")
    def _comparacion_completa(self):
        campos = (self.f0_camara_hz, self.diferencia_hz, self.diferencia_pct)
        if any(c is None for c in campos) and not all(c is None for c in campos):
            raise ValueError("la comparación va completa o toda en null")
        if self.medicion_id is None and self.f0_camara_hz is not None:
            raise ValueError("una comparación exige medicion_id")
        return self
