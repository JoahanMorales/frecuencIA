"""Simulacro de ciudad: edificios ficticios y rotulados, apagado por defecto."""

from fastapi import APIRouter

from app.services import simulacro

router = APIRouter(prefix="/api/simulacro", tags=["simulacro"])


@router.post("/encender")
def encender() -> dict:
    n = simulacro.encender()
    return {"encendido": n > 0, "edificios": n}


@router.post("/apagar")
def apagar() -> dict:
    n = simulacro.apagar()
    return {"encendido": n > 0, "edificios": n}
