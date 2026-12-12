"""Edificio monitoreado (IDEA.md §6)."""

from typing import Annotated

from pydantic import Field

from .comunes import Identificador, Modelo, Texto, TipoUso
from .estado import Estado
from .medicion import Medicion


class EdificioNuevo(Modelo):
    """Cuerpo de `POST /api/edificios`. El `id` lo asigna el servidor."""

    nombre: Texto
    tipo_uso: TipoUso
    pisos: Annotated[int, Field(ge=1)]
    lat: Annotated[float, Field(ge=-90, le=90)]
    lon: Annotated[float, Field(ge=-180, le=180)]
    es_maqueta: bool = False
    demo_data: bool = False  # verdadero en los edificios del simulacro


class Edificio(EdificioNuevo):
    id: Identificador
    linea_base_id: Identificador | None = None
    estado: Estado  # embebido al leer; no se guarda


class EdificioDetalle(Edificio):
    """`GET /api/edificios/{id}`: el edificio con su historial, del más antiguo al más reciente."""

    mediciones: list[Medicion] = Field(default_factory=list)


class LineaBaseEntrada(Modelo):
    """Cuerpo de `POST /api/edificios/{id}/linea-base`."""

    medicion_id: Identificador
