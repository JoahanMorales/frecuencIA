"""Nodo local: el servidor mide con la cámara (o un video) en un hilo y avisa por el bus."""

import queue

import pytest
from fastapi.testclient import TestClient

from app.config import obtener_config
from app.main import app
from app.schemas import Medicion, NodoEstado, NodoProgreso
from app.services import bus, nodo_local

ESPERA_S = 120


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pulso.sqlite3"))
    monkeypatch.setenv("NODO_LOCAL", "on")
    obtener_config.cache_clear()
    # Ninguna prueba usa cámara: la fuente es el video sintético del caso «sano».
    nodo_local.reiniciar(nodo_local.ProveedorSintetico("sano"))
    yield TestClient(app)
    nodo_local.esperar(ESPERA_S)
    nodo_local.reiniciar()
    obtener_config.cache_clear()


@pytest.fixture
def torre(cliente) -> str:
    return cliente.get("/api/edificios").json()[0]["id"]


def _zonas_del_video() -> dict:
    return nodo_local.ProveedorSintetico("sano").video().verdad["zonas"]


def _marcar_zonas(cliente) -> None:
    respuesta = cliente.put("/api/nodo/zonas", json=_zonas_del_video())
    assert respuesta.status_code == 200, respuesta.text


def test_medir_con_fuente_sintetica_guarda_una_medicion_aceptada(cliente, torre):
    _marcar_zonas(cliente)
    respuesta = cliente.post("/api/nodo/medir", json={"edificio_id": torre, "duracion_s": 20})
    assert respuesta.status_code == 202, respuesta.text
    assert respuesta.json()["midiendo"] is True
    assert nodo_local.esperar(ESPERA_S)

    estado = NodoEstado.model_validate(cliente.get("/api/nodo/estado").json())
    assert estado.midiendo is False
    assert estado.ultimo_error is None

    mediciones = cliente.get(f"/api/edificios/{torre}").json()["mediciones"]
    assert len(mediciones) == 1
    medicion = Medicion.model_validate(mediciones[0])
    assert medicion.aceptada is True
    assert medicion.origen == "sintetico" and medicion.demo_data is True
    assert abs(medicion.f0_hz - 4.2) <= 0.1


def test_publica_progreso_y_luego_medicion(cliente, torre):
    _marcar_zonas(cliente)
    cola = bus.suscribir()
    try:
        assert cliente.post("/api/nodo/medir", json={"edificio_id": torre}).status_code == 202
        assert nodo_local.esperar(ESPERA_S)
        tipos = []
        while True:
            try:
                tipo, datos = cola.get_nowait()
            except queue.Empty:
                break
            tipos.append(tipo)
            if tipo == "nodo_progreso":
                NodoProgreso.model_validate(datos)
    finally:
        bus.cancelar(cola)
    assert "nodo_progreso" in tipos
    assert tipos.index("medicion") > max(i for i, t in enumerate(tipos) if t == "nodo_progreso")
    assert tipos.index("estado") > tipos.index("medicion")


def test_segunda_medicion_simultanea_responde_409(cliente, torre):
    _marcar_zonas(cliente)
    primera = cliente.post("/api/nodo/medir", json={"edificio_id": torre})
    segunda = cliente.post("/api/nodo/medir", json={"edificio_id": torre})
    assert primera.status_code == 202
    assert segunda.status_code == 409
    assert "en curso" in segunda.json()["detail"]


def test_apagado_responde_404(cliente, monkeypatch):
    monkeypatch.setenv("NODO_LOCAL", "off")
    obtener_config.cache_clear()
    for metodo, ruta, cuerpo in (
        ("get", "/api/nodo/estado", None),
        ("get", "/api/nodo/cuadro.jpg", None),
        ("put", "/api/nodo/zonas", _zonas_del_video()),
        ("post", "/api/nodo/medir", {"edificio_id": "edi-x"}),
    ):
        respuesta = cliente.request(metodo, ruta, json=cuerpo)
        assert respuesta.status_code == 404, ruta
        assert respuesta.json()["detail"] == "El nodo local está apagado (NODO_LOCAL=off)."


def test_zonas_invalidas_responden_422(cliente):
    zonas = _zonas_del_video()
    sin_referencias = {**zonas, "referencias": zonas["referencias"][:2]}
    assert cliente.put("/api/nodo/zonas", json=sin_referencias).status_code == 422
    fuera_del_cuadro = {**zonas, "pisos": [{**zonas["pisos"][0], "x": 5000}]}
    respuesta = cliente.put("/api/nodo/zonas", json=fuera_del_cuadro)
    assert respuesta.status_code == 422
    assert cliente.get("/api/nodo/estado").json()["zonas"] is None
