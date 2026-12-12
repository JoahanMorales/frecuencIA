"""Nodo local: `/api/nodo/…` (docs/CONTRATO.md). Solo existe con `NODO_LOCAL=on`."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.config import obtener_config
from app.schemas import NodoEstado, NodoMedir, NodoMedirRespuesta, Zonas
from app.services import almacen, nodo_local

# Quien pide el cuadro de la cámara tiene que estar en esta misma máquina.
# `testclient` es el cliente en memoria de las pruebas: nunca llega por la red.
_LOCALES = {"127.0.0.1", "::1", "localhost", "testclient"}


def _encendido() -> None:
    if not obtener_config().nodo_local:
        raise HTTPException(404, "El nodo local está apagado (NODO_LOCAL=off).")


router = APIRouter(prefix="/api/nodo", tags=["nodo"], dependencies=[Depends(_encendido)])


@router.get("/estado", response_model=NodoEstado)
def estado() -> dict:
    return nodo_local.estado()


@router.get("/cuadro.jpg")
def cuadro(request: Request) -> Response:
    if request.client is None or request.client.host not in _LOCALES:
        raise HTTPException(403, "El cuadro de la cámara solo se entrega a esta misma máquina.")
    datos = nodo_local.cuadro_jpeg()
    if datos is None:
        raise HTTPException(503, "No hay cámara disponible (o hay una medición en curso).")
    return Response(datos, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.put("/zonas", response_model=Zonas)
def zonas(cuerpo: Zonas) -> dict:
    try:
        return nodo_local.guardar_zonas(cuerpo.model_dump(mode="json"))
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.post("/medir", response_model=NodoMedirRespuesta, status_code=202)
def medir(cuerpo: NodoMedir) -> dict:
    edificio = almacen.obtener_edificio(cuerpo.edificio_id)
    if edificio is None:
        raise HTTPException(404, f"No existe el edificio {cuerpo.edificio_id}.")
    try:
        iniciada_en = nodo_local.iniciar(edificio, cuerpo.duracion_s, cuerpo.como_linea_base)
    except nodo_local.NodoOcupado as error:
        raise HTTPException(409, str(error)) from error
    return {**cuerpo.model_dump(mode="json"), "midiendo": True, "iniciada_en": iniciada_en}
