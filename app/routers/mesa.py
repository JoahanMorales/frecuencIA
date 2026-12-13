"""Mesa sísmica: `/api/mesa/…` (docs/mesa.md). El servidor reenvía; la clave no sale de aquí."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services import mesa

router = APIRouter(prefix="/api/mesa", tags=["mesa"])


class MesaEstado(BaseModel):
    disponible: bool
    motivo: str | None
    arduino_conectado: bool
    temblando: bool
    # Nivel propio de la mesa, de 1 a 10. No es magnitud ni escala de Richter.
    intensidad: int | None
    segundos: int | None
    transcurrido_s: float | None
    fuerza_pct: int | None
    motor_pct: int | None
    escenario: str | None
    fase: int | None
    fases: int | None


class MesaSismo(BaseModel):
    intensidad: int = Field(ge=1, le=10)
    segundos: int = Field(ge=3, le=120)


class MesaEscenario(MesaSismo):
    nombre: Literal["replicas", "premonitor", "cercano", "lejano"]


class MesaOrden(BaseModel):
    ok: bool


def _ordenar(ruta: str, cuerpo: dict | None = None) -> dict:
    try:
        return mesa.ordenar(ruta, cuerpo)
    except mesa.MesaNoDisponible as error:
        raise HTTPException(503, str(error)) from error


@router.get("/estado", response_model=MesaEstado)
def estado() -> dict:
    return mesa.estado()


@router.post("/sismo", response_model=MesaOrden)
def sismo(cuerpo: MesaSismo) -> dict:
    return _ordenar("/api/sismo", cuerpo.model_dump())


@router.post("/escenario", response_model=MesaOrden)
def escenario(cuerpo: MesaEscenario) -> dict:
    return _ordenar("/api/escenario", cuerpo.model_dump())


@router.post("/parar", response_model=MesaOrden)
def parar() -> dict:
    return _ordenar("/api/parar")
