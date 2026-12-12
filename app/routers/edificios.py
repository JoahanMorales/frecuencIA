"""Edificios monitoreados, con su estado calculado al leer (docs/CONTRATO.md §3)."""

from fastapi import APIRouter, HTTPException

from app.schemas import Edificio, EdificioDetalle, EdificioNuevo, LineaBaseEntrada
from app.services import almacen, bus

router = APIRouter(prefix="/api/edificios", tags=["edificios"])


def _edificio(edificio_id: str) -> dict:
    edificio = almacen.edificio_con_estado(edificio_id)
    if edificio is None:
        raise HTTPException(404, f"No existe el edificio {edificio_id}.")
    return edificio


@router.get("", response_model=list[Edificio])
def listar(demo_data: bool | None = None) -> list[dict]:
    return almacen.edificios_con_estado(demo_data)


@router.post("", response_model=Edificio, status_code=201)
def crear(nuevo: EdificioNuevo) -> dict:
    return _edificio(almacen.crear_edificio(nuevo.model_dump(mode="json"))["id"])


@router.get("/{edificio_id}", response_model=EdificioDetalle)
def detalle(edificio_id: str) -> dict:
    return {**_edificio(edificio_id), "mediciones": almacen.mediciones_de(edificio_id)}


@router.post("/{edificio_id}/linea-base", response_model=Edificio)
def fijar_linea_base(edificio_id: str, entrada: LineaBaseEntrada) -> dict:
    _edificio(edificio_id)
    medicion = almacen.obtener_medicion(entrada.medicion_id)
    if medicion is None:
        raise HTTPException(404, f"No existe la medición {entrada.medicion_id}.")
    if medicion["edificio_id"] != edificio_id:
        raise HTTPException(409, f"La medición {entrada.medicion_id} es de otro edificio.")
    if not medicion["aceptada"]:
        raise HTTPException(
            409,
            f"La medición {entrada.medicion_id} no es aceptada: una medición rechazada no puede ser línea base.",
        )
    almacen.fijar_linea_base(edificio_id, entrada.medicion_id)
    edificio = _edificio(edificio_id)
    bus.publicar("estado", edificio["estado"])
    return edificio
