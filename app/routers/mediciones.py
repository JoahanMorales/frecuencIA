"""Mediciones que envía un nodo o guarda el nodo local (docs/CONTRATO.md §3)."""

from fastapi import APIRouter, HTTPException

from app.schemas import Medicion, MedicionEntrada
from app.services import almacen, bus

router = APIRouter(prefix="/api/mediciones", tags=["mediciones"])


@router.post("", response_model=Medicion, status_code=201)
def guardar(entrada: MedicionEntrada) -> dict:
    if almacen.obtener_edificio(entrada.edificio_id) is None:
        raise HTTPException(404, f"No existe el edificio {entrada.edificio_id}.")
    medicion = almacen.guardar_medicion(entrada.model_dump(mode="json"))
    bus.publicar("medicion", medicion)
    bus.publicar("estado", almacen.edificio_con_estado(entrada.edificio_id)["estado"])
    return medicion
