"""Tiempo real por SSE: `GET /api/stream` reenvía lo que se publica en el bus."""

import json
import socket
import threading
import time

import httpx
import pytest
import uvicorn

from app.main import app
from app.services import bus


@pytest.fixture
def servidor():
    """Un uvicorn real en un hilo: el stream nunca termina, así que se lee por la red."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="warning"))
    hilo = threading.Thread(target=server.run, daemon=True)
    hilo.start()
    limite = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < limite, "uvicorn no arrancó"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{puerto}"
    server.should_exit = True
    hilo.join(timeout=10)


def _leer_mensaje(lineas) -> dict:
    """Lee líneas hasta un mensaje completo (con `event`); ignora comentarios."""
    mensaje: dict = {}
    for linea in lineas:
        if linea.startswith(":"):
            continue
        if linea == "":
            if "event" in mensaje:
                return mensaje
            continue
        campo, _, valor = linea.partition(":")
        mensaje[campo] = valor.removeprefix(" ")
    raise AssertionError("el stream terminó sin mensaje")


def test_el_stream_entrega_una_medicion_publicada(servidor):
    medicion = {"id": "med-prueba", "edificio_id": "edi-torre-a", "f0_hz": 4.2}
    with (
        httpx.Client(timeout=10) as cliente,
        cliente.stream("GET", f"{servidor}/api/stream", headers={"Last-Event-ID": "41"}) as respuesta,
    ):
        assert respuesta.status_code == 200
        assert respuesta.headers["content-type"].startswith("text/event-stream")
        lineas = respuesta.iter_lines()
        # El servidor abre con un comentario cuando ya está suscrito al bus.
        assert next(lineas).startswith(":")
        bus.publicar("medicion", medicion)
        mensaje = _leer_mensaje(lineas)

    assert mensaje["event"] == "medicion"
    assert json.loads(mensaje["data"]) == medicion
    # Tras reconectar con Last-Event-ID 41, los ids siguen creciendo: nunca se repite uno.
    assert int(mensaje["id"]) == 42
