"""Historial de pruebas de un edificio (docs/historial.md)."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.schemas import CalculadoCon, Color, EventoSismico, Origen, TextoEstado
from app.schemas.comunes import (
    CaidaPct,
    FechaUTC,
    FrecuenciaHz,
    Identificador,
    IncertidumbreHz,
    Modelo,
    UPct,
)
from app.services import historial

router = APIRouter(prefix="/api/edificios", tags=["historial"])

Conteo = Annotated[int, Field(ge=0)]


class EstadoEnElMomento(Modelo):
    """El semáforo del edificio justo después de una medición, contra su línea base."""

    color: Color
    caida_pct: CaidaPct | None = None
    u_pct: UPct | None = None
    texto: TextoEstado
    nota: str | None = None
    calculado_con: CalculadoCon


class PuntoHistorial(Modelo):
    medicion_id: Identificador
    tomada_en: FechaUTC
    origen: Origen
    demo_data: bool
    f0_hz: FrecuenciaHz | None = None
    incertidumbre_hz: IncertidumbreHz | None = None
    aceptada: bool
    motivo_rechazo: str | None = None
    evento_id: Identificador | None = None
    caida_desde_inicio_pct: CaidaPct | None = None
    u_desde_inicio_pct: UPct | None = None
    caida_desde_anterior_pct: CaidaPct | None = None
    u_desde_anterior_pct: UPct | None = None
    estado: EstadoEnElMomento


class ExtremoHistorial(Modelo):
    medicion_id: Identificador
    tomada_en: FechaUTC
    f0_hz: FrecuenciaHz
    incertidumbre_hz: IncertidumbreHz


class ResumenHistorial(Modelo):
    primera: ExtremoHistorial | None = None
    ultima: ExtremoHistorial | None = None
    caida_total_pct: CaidaPct | None = None
    u_caida_total_pct: UPct | None = None
    caida_total_hz: float | None = None
    incertidumbre_caida_total_hz: IncertidumbreHz | None = None
    aceptadas: Conteo
    rechazadas: Conteo
    eventos_en_medio: Conteo
    nota: str | None = None


class Historial(Modelo):
    """`GET /api/edificios/{id}/historial`."""

    edificio_id: Identificador
    desde: FechaUTC | None = None
    hasta: FechaUTC | None = None
    linea_base_id: Identificador | None = None
    demo_data: bool
    serie: list[PuntoHistorial]
    eventos: list[EventoSismico]
    resumen: ResumenHistorial | None = None


@router.get("/{edificio_id}/historial", response_model=Historial)
def leer(
    edificio_id: str, desde: FechaUTC | None = None, hasta: FechaUTC | None = None
) -> dict:
    """Todas las pruebas del edificio, de la más antigua a la más reciente, y su resumen."""
    resultado = historial.construir(edificio_id, desde, hasta)
    if resultado is None:
        raise HTTPException(404, f"No existe el edificio {edificio_id}.")
    return resultado
