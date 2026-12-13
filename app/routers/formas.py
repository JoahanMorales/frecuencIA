"""Formas de una medición: `PUT /api/nodo/formas` y `GET /api/mediciones/{id}/…` (docs/formas.md)."""

from fastapi import APIRouter, HTTPException, Request, Response

from app.services import almacen
from app.services import formas as servicio
from app.services.formas import Formas, FormasEntrada

# Las mismas direcciones que `GET /api/nodo/cuadro.jpg`: quien pide está en esta máquina.
# `testclient` es el cliente en memoria de las pruebas: nunca llega por la red.
_LOCALES = {"127.0.0.1", "::1", "localhost", "testclient"}

router = APIRouter(tags=["formas"])


def _es_local(request: Request) -> bool:
    return request.client is not None and request.client.host in _LOCALES


@router.put("/api/nodo/formas", response_model=Formas)
def guardar(cuerpo: FormasEntrada, request: Request) -> dict:
    medicion = almacen.obtener_medicion(cuerpo.medicion_id)
    if medicion is None:
        raise HTTPException(404, f"No existe la medición {cuerpo.medicion_id}.")
    edificio = almacen.obtener_edificio(medicion["edificio_id"])
    if edificio is None:
        raise HTTPException(404, f"No existe el edificio {medicion['edificio_id']}.")
    foto = None
    if cuerpo.referencia_jpg_base64 is not None:
        if not _es_local(request):
            raise HTTPException(
                403,
                "La foto de referencia no sale de la máquina del nodo: envíe las formas sin "
                "«referencia_jpg_base64».",
            )
        try:
            foto = servicio.decodificar_foto(cuerpo.referencia_jpg_base64)
        except servicio.FotoNoPermitida as error:
            raise HTTPException(422, str(error)) from error
    return servicio.guardar(cuerpo, medicion, edificio, foto)


@router.get("/api/mediciones/{medicion_id}/formas", response_model=Formas)
def leer(medicion_id: str) -> dict:
    formas = servicio.obtener(medicion_id)
    if formas is None:
        raise HTTPException(404, f"La medición {medicion_id} no tiene formas guardadas.")
    return formas


@router.get("/api/mediciones/{medicion_id}/referencia.jpg")
def referencia(medicion_id: str, request: Request) -> Response:
    datos = servicio.foto_de_referencia(medicion_id)
    if datos is None:
        # También para un edificio que no es maqueta: de esos no se guarda imagen.
        raise HTTPException(404, f"La medición {medicion_id} no tiene foto de referencia.")
    if not _es_local(request):
        raise HTTPException(403, "La foto de referencia solo se entrega a la misma máquina del nodo.")
    return Response(datos, media_type="image/jpeg", headers={"Cache-Control": "no-store"})
