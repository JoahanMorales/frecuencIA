"""Referencias: la frecuencia medida con otro instrumento, comparada con la cámara (docs/CONTRATO.md)."""

from fastapi import APIRouter, HTTPException

from app.schemas import Referencia, ReferenciaComparada, ReferenciaNueva
from app.services import almacen, referencias

router = APIRouter(prefix="/api/edificios", tags=["referencias"])


def _existe(edificio_id: str) -> None:
    if almacen.obtener_edificio(edificio_id) is None:
        raise HTTPException(404, f"No existe el edificio {edificio_id}.")


@router.get("/{edificio_id}/referencias", response_model=list[ReferenciaComparada])
def listar(edificio_id: str) -> list[dict]:
    _existe(edificio_id)
    mediciones = almacen.mediciones_de(edificio_id)
    return [
        referencias.comparar(r, mediciones) for r in almacen.referencias_de(edificio_id)
    ]


@router.post("/{edificio_id}/referencias", response_model=Referencia, status_code=201)
def crear(edificio_id: str, nueva: ReferenciaNueva) -> dict:
    _existe(edificio_id)
    if nueva.csv_texto is not None:
        try:
            f0_hz = referencias.frecuencia_de_csv(nueva.csv_texto)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
    else:
        f0_hz = nueva.f0_hz
    tomada_en = (
        nueva.tomada_en.isoformat().replace("+00:00", "Z")
        if nueva.tomada_en
        else almacen.ahora()
    )
    mediciones = almacen.mediciones_de(edificio_id)
    if nueva.medicion_id is not None:
        elegida = next((m for m in mediciones if m["id"] == nueva.medicion_id), None)
        if elegida is None:
            raise HTTPException(
                404, f"No existe la medición {nueva.medicion_id} de este edificio."
            )
    else:
        elegida = referencias.medicion_mas_cercana(mediciones, tomada_en)
    return almacen.guardar_referencia(
        {
            "edificio_id": edificio_id,
            "instrumento": nueva.instrumento,
            "f0_hz": f0_hz,
            "tomada_en": tomada_en,
            "medicion_id": elegida["id"] if elegida else None,
        }
    )
