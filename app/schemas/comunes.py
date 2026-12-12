"""Tipos y convenciones comunes del contrato (IDEA.md §6).

Convenciones:
- La unidad va en el nombre del campo: `_hz`, `_s`, `_pct`, `_px`, `_ms`.
- Los tiempos son ISO 8601 en UTC (`2026-12-12T08:00:00Z`). Un tiempo sin zona se rechaza.
- `_pct` va de 0 a 100 con un decimal.
- Lo no medido es `null`, nunca 0.
"""

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field

TipoUso = Literal["hospital", "escuela", "vivienda", "otro"]
Origen = Literal["camara", "archivo", "sintetico"]
Color = Literal["gris", "verde", "amarillo", "rojo"]
Redaccion = Literal["claude", "plantilla"]


def _a_utc(valor: datetime) -> datetime:
    return valor.astimezone(UTC)


def _un_decimal(valor: float) -> float:
    return round(valor, 1)


# Tiempo con zona, normalizado a UTC; se serializa con sufijo `Z`.
FechaUTC = Annotated[AwareDatetime, AfterValidator(_a_utc)]

# Porcentaje de 0 a 100 con un decimal.
Pct = Annotated[float, Field(ge=0, le=100), AfterValidator(_un_decimal)]
# Caída de frecuencia: como mucho 100; negativa si la frecuencia subió.
CaidaPct = Annotated[float, Field(ge=-1000, le=100), AfterValidator(_un_decimal)]
# Incertidumbre relativa: no negativa; puede pasar de 100 en una medición muy mala.
UPct = Annotated[float, Field(ge=0), AfterValidator(_un_decimal)]

FrecuenciaHz = Annotated[float, Field(gt=0)]
IncertidumbreHz = Annotated[float, Field(ge=0)]
Identificador = Annotated[str, Field(min_length=1, max_length=64)]
Texto = Annotated[str, Field(min_length=1)]


class Modelo(BaseModel):
    """Base de los esquemas: ignora campos de más y quita espacios sobrantes."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)
