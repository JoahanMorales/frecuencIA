"""Informe para Protección Civil de un evento sísmico (docs/CONTRATO.md §3)."""

from fastapi import APIRouter, HTTPException

from app.schemas import Informe
from app.services import almacen, informe

router = APIRouter(prefix="/api/eventos", tags=["informe"])


def _no_existe(evento_id: str) -> HTTPException:
    return HTTPException(404, f"No existe el evento {evento_id}.")


@router.post("/{evento_id}/informe", response_model=Informe, status_code=201)
def generar(evento_id: str) -> dict:
    try:
        nuevo = informe.generar(evento_id)
    except KeyError:
        raise _no_existe(evento_id) from None
    return almacen.guardar_informe(nuevo)


@router.get("/{evento_id}/informe", response_model=Informe)
def ultimo(evento_id: str) -> dict:
    if almacen.obtener_evento(evento_id) is None:
        raise _no_existe(evento_id)
    guardado = almacen.ultimo_informe(evento_id)
    if guardado is None:
        raise HTTPException(404, f"Todavía no hay un informe del evento {evento_id}.")
    return guardado
