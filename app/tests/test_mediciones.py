"""API de mediciones: guardar, recalcular el estado y avisar por el bus."""

import json
import queue
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import obtener_config
from app.main import app
from app.schemas import Estado, Medicion
from app.services import bus

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def _entrada(nombre: str, edificio_id: str) -> dict:
    datos = json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))
    datos.pop("id")
    datos.pop("evento_id")
    datos["edificio_id"] = edificio_id
    return datos


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pulso.sqlite3"))
    obtener_config.cache_clear()
    yield TestClient(app)
    obtener_config.cache_clear()


@pytest.fixture
def torre(cliente) -> str:
    return cliente.get("/api/edificios").json()[0]["id"]


def _con_linea_base(cliente, torre) -> dict:
    sana = cliente.post("/api/mediciones", json=_entrada("medicion_sana.json", torre)).json()
    assert cliente.post(f"/api/edificios/{torre}/linea-base", json={"medicion_id": sana["id"]}).status_code == 200
    return sana


def test_medicion_danada_tras_linea_base_sana_lo_pone_en_rojo(cliente, torre):
    sana = _con_linea_base(cliente, torre)
    respuesta = cliente.post("/api/mediciones", json=_entrada("medicion_danada.json", torre))
    assert respuesta.status_code == 201
    danada = respuesta.json()
    Medicion.model_validate(danada)
    assert danada["id"] != sana["id"]
    assert danada["evento_id"] is None

    edificio = cliente.get(f"/api/edificios/{torre}").json()
    estado = edificio["estado"]
    assert estado["color"] == "rojo"
    assert estado["texto"] == "Revisar primero"
    # 4.2 → 3.4 Hz con ± 0.05 Hz en cada una: las cifras salen del cálculo.
    assert estado["caida_pct"] == 19.0
    assert estado["u_pct"] == 1.7
    assert estado["prioridad"] == 1
    assert estado["calculado_con"] == {"linea_base_id": sana["id"], "medicion_id": danada["id"]}
    assert [m["id"] for m in edificio["mediciones"]] == [sana["id"], danada["id"]]
    # El otro edificio no cambia y no entra en el orden de inspección.
    otro = cliente.get("/api/edificios").json()[1]["estado"]
    assert otro["color"] == "gris" and otro["prioridad"] is None


def test_una_medicion_rechazada_no_cambia_el_color(cliente, torre):
    sana = _con_linea_base(cliente, torre)
    respuesta = cliente.post("/api/mediciones", json=_entrada("medicion_rechazada.json", torre))
    assert respuesta.status_code == 201
    assert respuesta.json()["aceptada"] is False

    edificio = cliente.get(f"/api/edificios/{torre}").json()
    assert edificio["estado"]["color"] == "verde"
    assert edificio["estado"]["calculado_con"]["medicion_id"] == sana["id"]
    # La rechazada queda en el historial, con su motivo.
    assert [m["aceptada"] for m in edificio["mediciones"]] == [True, False]
    assert edificio["mediciones"][1]["motivo_rechazo"]


def test_guardar_una_medicion_publica_en_el_bus(cliente, torre):
    _con_linea_base(cliente, torre)
    cola = bus.suscribir()
    try:
        danada = cliente.post("/api/mediciones", json=_entrada("medicion_danada.json", torre)).json()
        avisos = [cola.get(timeout=1), cola.get(timeout=1)]
        with pytest.raises(queue.Empty):
            cola.get_nowait()
    finally:
        bus.cancelar(cola)
    assert [tipo for tipo, _ in avisos] == ["medicion", "estado"]
    assert avisos[0][1] == danada
    estado = avisos[1][1]
    Estado.model_validate(estado)
    assert estado["edificio_id"] == torre
    assert estado["color"] == "rojo"

    # Tras cancelar la suscripción ya no llega nada.
    cliente.post("/api/mediciones", json=_entrada("medicion_rechazada.json", torre))
    assert cola.empty()


def test_fijar_la_linea_base_publica_el_estado(cliente, torre):
    sana = cliente.post("/api/mediciones", json=_entrada("medicion_sana.json", torre)).json()
    cola = bus.suscribir()
    try:
        cliente.post(f"/api/edificios/{torre}/linea-base", json={"medicion_id": sana["id"]})
        tipo, estado = cola.get(timeout=1)
    finally:
        bus.cancelar(cola)
    assert tipo == "estado"
    assert estado["edificio_id"] == torre and estado["color"] == "verde"


def test_medicion_invalida_responde_422(cliente, torre):
    sana = _entrada("medicion_sana.json", torre)
    invalidas = [
        {**sana, "f0_hz": -1.0},
        {**sana, "aceptada": False, "motivo_rechazo": None},
        {**sana, "demo_data": False},
        {**sana, "tomada_en": "2026-12-12T08:00:00"},
    ]
    for cuerpo in invalidas:
        respuesta = cliente.post("/api/mediciones", json=cuerpo)
        assert respuesta.status_code == 422, cuerpo
        assert isinstance(respuesta.json()["detail"], list)
    assert cliente.get(f"/api/edificios/{torre}").json()["mediciones"] == []

    desconocido = cliente.post("/api/mediciones", json={**sana, "edificio_id": "edi-desconocido"})
    assert desconocido.status_code == 404
    assert desconocido.json() == {"detail": "No existe el edificio edi-desconocido."}
