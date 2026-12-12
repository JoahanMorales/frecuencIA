"""Informe para Protección Civil (IDEA.md §4 paso 4 y §6)."""

from pydantic import Field, model_validator

from .comunes import FechaUTC, Identificador, Modelo, Redaccion, Texto
from .evento import RenglonPrioridad

# IDEA.md §1 «Qué es y qué no es». Va en cada informe, en el mapa y en el pitch.
AVISO_TAMIZAJE = (
    "Pulso Urbano es tamizaje para priorizar inspecciones. "
    "No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural."
)


class RenglonInforme(RenglonPrioridad):
    """Un edificio del orden de inspección con su porqué en lenguaje llano."""

    porque: Texto


class Informe(Modelo):
    evento_id: Identificador
    generado_en: FechaUTC
    redaccion: Redaccion
    demo_data: (
        bool  # verdadero si algún renglón sale de datos sintéticos o del simulacro
    )
    orden: list[RenglonInforme] = Field(default_factory=list)
    texto: Texto
    aviso_tamizaje: Texto

    @model_validator(mode="after")
    def _demo_data_coherente(self):
        if any(renglon.demo_data for renglon in self.orden) and not self.demo_data:
            raise ValueError("un informe con renglones demo_data exige demo_data: true")
        return self
