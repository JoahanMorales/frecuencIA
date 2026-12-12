"""Zonas de seguimiento sobre el cuadro de la cámara, en pixeles (IDEA.md §5 paso 1)."""

from typing import Annotated

from pydantic import Field, model_validator

from .comunes import Modelo

_Origen = Annotated[int, Field(ge=0)]
_Lado = Annotated[int, Field(gt=0)]

MIN_REFERENCIAS = 3


class ZonaReferencia(Modelo):
    """Rectángulo que no debe moverse: (x, y) es la esquina superior izquierda."""

    x: _Origen
    y: _Origen
    ancho: _Lado
    alto: _Lado


class ZonaPiso(ZonaReferencia):
    n: Annotated[int, Field(ge=1)]  # número de piso; 1 es el más bajo


class Zonas(Modelo):
    pisos: Annotated[list[ZonaPiso], Field(min_length=1)]
    referencias: Annotated[list[ZonaReferencia], Field(min_length=MIN_REFERENCIAS)]

    @model_validator(mode="after")
    def _pisos_sin_repetir(self):
        numeros = [zona.n for zona in self.pisos]
        if len(set(numeros)) != len(numeros):
            raise ValueError(
                "cada piso lleva una sola zona: hay números de piso repetidos"
            )
        return self
