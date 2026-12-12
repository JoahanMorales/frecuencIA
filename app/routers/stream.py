"""Tiempo real por SSE (docs/CONTRATO.md §3 y §4).

Cada conexión se suscribe al bus y numera sus mensajes a partir del `Last-Event-ID` que
mande el navegador al reconectar: los ids siempre crecen y nunca se repite uno, aunque el
servidor se haya reiniciado. Lo publicado durante un corte no se reenvía.
"""

import asyncio
import json
import queue
import time

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.services import bus

router = APIRouter(prefix="/api", tags=["stream"])

LATIDO_S = 15.0
ESPERA_COLA_S = 1.0  # cada cuánto se revisa si el cliente se fue


def _primer_id(ultimo: str | None) -> int:
    try:
        return max(int(ultimo or 0), 0) + 1
    except ValueError:
        return 1


def _mensaje(numero: int, tipo: str, datos: dict) -> str:
    return f"id: {numero}\nevent: {tipo}\ndata: {json.dumps(datos, ensure_ascii=False)}\n\n"


async def _mensajes(request: Request, cola: queue.Queue, numero: int):
    try:
        yield ": conectado\n\n"
        ultimo_envio = time.monotonic()
        while not await request.is_disconnected():
            try:
                tipo, datos = await asyncio.to_thread(cola.get, True, ESPERA_COLA_S)
            except queue.Empty:
                if time.monotonic() - ultimo_envio >= LATIDO_S:
                    ultimo_envio = time.monotonic()
                    yield ": latido\n\n"
                continue
            yield _mensaje(numero, tipo, datos)
            numero += 1
            ultimo_envio = time.monotonic()
    finally:
        bus.cancelar(cola)


@router.get("/stream")
async def stream(request: Request) -> StreamingResponse:
    cola = bus.suscribir()  # antes de responder: nada publicado desde aquí se pierde
    return StreamingResponse(
        _mensajes(request, cola, _primer_id(request.headers.get("last-event-id"))),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
