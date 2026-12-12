"""Estado: el semáforo derivado de un edificio (IDEA.md §5 paso 7)."""

from typing import Annotated, Literal

from pydantic import Field, model_validator

from .comunes import CaidaPct, Color, Identificador, Modelo, UPct

TEXTO_SIN_LINEA_BASE = "Sin línea base"
TEXTO_PENDIENTE = "Pendiente de medir tras el sismo"
TEXTO_NO_CONCLUYENTE = "Medición no concluyente"
TEXTO_ROJO = "Revisar primero"
TEXTO_AMARILLO = "Revisar pronto"
TEXTO_VERDE = "Sin cambio medible"
NOTA_FRECUENCIA_SUBIO = "la frecuencia subió; revisar la línea base"

TextoEstado = Literal[
    "Sin línea base",
    "Pendiente de medir tras el sismo",
    "Medición no concluyente",
    "Revisar primero",
    "Revisar pronto",
    "Sin cambio medible",
]

TEXTOS_POR_COLOR: dict[str, tuple[str, ...]] = {
    "gris": (TEXTO_SIN_LINEA_BASE, TEXTO_PENDIENTE, TEXTO_NO_CONCLUYENTE),
    "rojo": (TEXTO_ROJO,),
    "amarillo": (TEXTO_AMARILLO,),
    "verde": (TEXTO_VERDE,),
}


class CalculadoCon(Modelo):
    """Las dos mediciones con las que se calculó el estado."""

    linea_base_id: Identificador | None = None
    medicion_id: Identificador | None = None


class Estado(Modelo):
    edificio_id: Identificador
    color: Color
    caida_pct: CaidaPct | None = None
    u_pct: UPct | None = None
    texto: TextoEstado
    nota: str | None = None
    # Lugar en el orden de inspección (1 = primero); null si no entra (gris y verde).
    prioridad: Annotated[int, Field(ge=1)] | None = None
    calculado_con: CalculadoCon = Field(default_factory=CalculadoCon)

    @model_validator(mode="after")
    def _coherencia(self):
        if self.texto not in TEXTOS_POR_COLOR[self.color]:
            raise ValueError(
                f"el texto «{self.texto}» no corresponde al color {self.color}"
            )
        sin_base = self.calculado_con.linea_base_id is None
        if sin_base != (self.texto == TEXTO_SIN_LINEA_BASE):
            raise ValueError(
                "sin línea base el estado es gris «Sin línea base», y solo entonces"
            )
        sin_medicion = self.calculado_con.medicion_id is None
        if sin_base or sin_medicion:
            if self.caida_pct is not None or self.u_pct is not None:
                raise ValueError(
                    "sin las dos mediciones, caida_pct y u_pct son null, nunca 0"
                )
            if self.color != "gris":
                raise ValueError("sin las dos mediciones el color es gris")
        elif self.texto == TEXTO_PENDIENTE:
            raise ValueError("«Pendiente de medir tras el sismo» no lleva medicion_id")
        elif self.caida_pct is None or self.u_pct is None:
            raise ValueError(
                "con las dos mediciones, caida_pct y u_pct son obligatorios"
            )
        if self.prioridad is not None and self.color not in ("rojo", "amarillo"):
            raise ValueError("solo rojo y amarillo entran en el orden de inspección")
        return self
