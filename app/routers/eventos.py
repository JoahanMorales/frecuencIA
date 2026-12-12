"""Eventos sísmicos y orden de inspección (docs/CONTRATO.md §3)."""

from fastapi import APIRouter, HTTPException

from app.schemas import EventoNuevo, EventoSismico, Prioridad
from app.services import almacen, bus, semaforo

router = APIRouter(prefix="/api/eventos", tags=["eventos"])


def _evento(evento_id: str) -> dict:
    evento = almacen.obtener_evento(evento_id)
    if evento is None:
        raise HTTPException(404, f"No existe el evento {evento_id}.")
    return evento


@router.get("", response_model=list[EventoSismico])
def listar() -> list[dict]:
    return almacen.listar_eventos()


@router.post("", response_model=EventoSismico, status_code=201)
def abrir(nuevo: EventoNuevo) -> dict:
    try:
        evento = almacen.crear_evento(nuevo.nombre)
    except almacen.EventoYaAbierto as error:
        raise HTTPException(409, str(error)) from error
    bus.publicar("evento", evento)
    return evento


@router.get("/abierto", response_model=EventoSismico | None)
def abierto() -> dict | None:
    return almacen.evento_abierto()


@router.post("/{evento_id}/cerrar", response_model=EventoSismico)
def cerrar(evento_id: str) -> dict:
    if _evento(evento_id)["cerrado_en"] is not None:
        raise HTTPException(409, f"El evento {evento_id} ya estaba cerrado.")
    evento = almacen.cerrar_evento(evento_id)
    bus.publicar("evento", evento)
    return evento


@router.get("/{evento_id}/prioridad", response_model=Prioridad)
def prioridad(evento_id: str) -> dict:
    """Rojos y amarillos en orden de inspección; aparte, los que no se midieron en el evento."""
    _evento(evento_id)
    candidatos, sin_medir = [], []
    for edificio in almacen.listar_edificios():
        datos = {
            "edificio_id": edificio["id"],
            "nombre": edificio["nombre"],
            "tipo_uso": edificio["tipo_uso"],
            "demo_data": edificio["demo_data"],
        }
        actual = almacen.ultima_aceptada(edificio["id"], evento_id=evento_id)
        if actual is None:
            sin_medir.append(datos)
            continue
        base = almacen.obtener_medicion(edificio["linea_base_id"]) if edificio["linea_base_id"] else None
        if base is None:
            continue  # sin línea base no hay caída que ordenar
        estado = semaforo.clasificar(
            base["f0_hz"], base["incertidumbre_hz"], actual["f0_hz"], actual["incertidumbre_hz"]
        )
        candidatos.append(
            {
                **datos,
                "color": estado["color"],
                "texto": estado["texto"],
                "caida_pct": estado["caida_pct"],
                "u_pct": estado["u_pct"],
                "f_base_hz": base["f0_hz"],
                "incertidumbre_base_hz": base["incertidumbre_hz"],
                "f_actual_hz": actual["f0_hz"],
                "incertidumbre_actual_hz": actual["incertidumbre_hz"],
            }
        )
    return {"evento_id": evento_id, "orden": semaforo.ordenar(candidatos), "sin_medir": sin_medir}
