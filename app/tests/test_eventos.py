"""Eventos sísmicos y lista de prioridad de inspección (docs/CONTRATO.md §3)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import obtener_config
from app.main import app
from app.schemas import EventoSismico, Prioridad

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def _entrada(nombre: str, edificio_id: str, **cambios) -> dict:
    datos = json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))
    datos.pop("id")
    datos.pop("evento_id")
    datos["edificio_id"] = edificio_id
    datos.update(cambios)
    return datos


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pulso.sqlite3"))
    obtener_config.cache_clear()
    yield TestClient(app)
    obtener_config.cache_clear()


@pytest.fixture
def torres(cliente) -> list[str]:
    """Las dos maquetas, cada una con línea base sana (4.2 Hz)."""
    ids = [e["id"] for e in cliente.get("/api/edificios").json()]
    for edificio_id in ids:
        sana = cliente.post("/api/mediciones", json=_entrada("medicion_sana.json", edificio_id)).json()
        respuesta = cliente.post(f"/api/edificios/{edificio_id}/linea-base", json={"medicion_id": sana["id"]})
        assert respuesta.status_code == 200
    return ids


def test_solo_un_evento_abierto_a_la_vez(cliente):
    primero = cliente.post("/api/eventos", json={"nombre": "Sismo de prueba"})
    assert primero.status_code == 201
    evento = EventoSismico.model_validate(primero.json())
    assert evento.cerrado_en is None

    segundo = cliente.post("/api/eventos", json={"nombre": "Otro sismo"})
    assert segundo.status_code == 409
    assert isinstance(segundo.json()["detail"], str)

    assert cliente.get("/api/eventos/abierto").json()["id"] == evento.id

    cerrado = cliente.post(f"/api/eventos/{evento.id}/cerrar")
    assert cerrado.status_code == 200
    assert cerrado.json()["cerrado_en"] is not None
    assert cliente.post(f"/api/eventos/{evento.id}/cerrar").status_code == 409
    assert cliente.post("/api/eventos/evt-desconocido/cerrar").status_code == 404
    assert cliente.get("/api/eventos/abierto").json() is None

    otro = cliente.post("/api/eventos", json={"nombre": "Otro sismo"})
    assert otro.status_code == 201
    assert [e["id"] for e in cliente.get("/api/eventos").json()] == [otro.json()["id"], evento.id]


def test_la_prioridad_pone_primero_al_de_mayor_caida(cliente, torres):
    torre_a, torre_b = torres
    evento = cliente.post("/api/eventos", json={"nombre": "Sismo de prueba"}).json()
    # Torre A cae 19 % (3.4 Hz); Torre B cae 28.6 % (3.0 Hz): B va primero.
    cliente.post("/api/mediciones", json=_entrada("medicion_danada.json", torre_a))
    cliente.post("/api/mediciones", json=_entrada("medicion_danada.json", torre_b, f0_hz=3.0))

    respuesta = cliente.get(f"/api/eventos/{evento['id']}/prioridad")
    assert respuesta.status_code == 200
    prioridad = Prioridad.model_validate(respuesta.json())
    assert prioridad.evento_id == evento["id"]
    assert [(r.edificio_id, r.prioridad, r.color) for r in prioridad.orden] == [
        (torre_b, 1, "rojo"),
        (torre_a, 2, "rojo"),
    ]
    assert prioridad.orden[0].f_base_hz == 4.2
    assert prioridad.orden[0].f_actual_hz == 3.0
    assert prioridad.sin_medir == []

    assert cliente.get("/api/eventos/evt-desconocido/prioridad").status_code == 404


def test_edificio_sin_medicion_en_el_evento_sale_como_sin_medir(cliente, torres):
    torre_a, torre_b = torres
    evento = cliente.post("/api/eventos", json={"nombre": "Sismo de prueba"}).json()
    cliente.post("/api/mediciones", json=_entrada("medicion_danada.json", torre_a))
    # Una rechazada dentro del evento no cuenta como medido.
    cliente.post("/api/mediciones", json=_entrada("medicion_rechazada.json", torre_b))

    prioridad = Prioridad.model_validate(cliente.get(f"/api/eventos/{evento['id']}/prioridad").json())
    assert [r.edificio_id for r in prioridad.orden] == [torre_a]
    assert [e.edificio_id for e in prioridad.sin_medir] == [torre_b]
    assert prioridad.sin_medir[0].nombre == "Torre B · maqueta"
