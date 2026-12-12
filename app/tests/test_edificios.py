"""API de edificios: maquetas iniciales, estado gris, línea base y evento abierto."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import obtener_config
from app.main import app
from app.schemas import Edificio, EdificioDetalle
from app.services import almacen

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


def test_la_base_vacia_carga_las_maquetas(cliente):
    respuesta = cliente.get("/api/edificios")
    assert respuesta.status_code == 200
    edificios = respuesta.json()
    assert [e["nombre"] for e in edificios] == ["Torre A · maqueta", "Torre B · maqueta"]
    for edificio in edificios:
        Edificio.model_validate(edificio)
        assert edificio["es_maqueta"] is True
        assert edificio["linea_base_id"] is None
    # La carga inicial ocurre una sola vez: leer de nuevo no duplica.
    assert len(cliente.get("/api/edificios").json()) == 2


def test_edificio_sin_linea_base_esta_en_gris(cliente, torre):
    estado = cliente.get("/api/edificios").json()[0]["estado"]
    assert estado["color"] == "gris"
    assert estado["texto"] == "Sin línea base"
    assert estado["caida_pct"] is None
    assert estado["u_pct"] is None
    assert estado["calculado_con"] == {"linea_base_id": None, "medicion_id": None}

    # Una medición aceptada sin fijarla como línea base no lo saca del gris.
    assert cliente.post("/api/mediciones", json=_entrada("medicion_sana.json", torre)).status_code == 201
    detalle = cliente.get(f"/api/edificios/{torre}")
    assert detalle.status_code == 200
    EdificioDetalle.model_validate(detalle.json())
    assert detalle.json()["estado"]["color"] == "gris"
    assert detalle.json()["estado"]["caida_pct"] is None
    assert len(detalle.json()["mediciones"]) == 1


def test_crear_edificio_responde_201_en_gris_y_404_si_no_existe(cliente):
    nuevo = {"nombre": "Torre C · maqueta", "tipo_uso": "otro", "pisos": 3, "lat": 19.4327, "lon": -99.1331}
    respuesta = cliente.post("/api/edificios", json=nuevo)
    assert respuesta.status_code == 201
    creado = respuesta.json()
    Edificio.model_validate(creado)
    assert creado["estado"]["texto"] == "Sin línea base"
    assert creado["es_maqueta"] is False and creado["demo_data"] is False
    assert cliente.get(f"/api/edificios/{creado['id']}").json()["nombre"] == "Torre C · maqueta"

    falta = cliente.get("/api/edificios/edi-desconocido")
    assert falta.status_code == 404
    assert falta.json() == {"detail": "No existe el edificio edi-desconocido."}
    assert cliente.post("/api/edificios", json={**nuevo, "pisos": 0}).status_code == 422


def test_no_se_fija_linea_base_con_medicion_rechazada(cliente, torre):
    rechazada = cliente.post("/api/mediciones", json=_entrada("medicion_rechazada.json", torre)).json()
    respuesta = cliente.post(f"/api/edificios/{torre}/linea-base", json={"medicion_id": rechazada["id"]})
    assert respuesta.status_code == 409
    assert "aceptada" in respuesta.json()["detail"]
    assert cliente.get(f"/api/edificios/{torre}").json()["linea_base_id"] is None

    # Tampoco con la medición de otro edificio, ni con una que no existe.
    otra = cliente.get("/api/edificios").json()[1]["id"]
    ajena = cliente.post("/api/mediciones", json=_entrada("medicion_sana.json", otra)).json()
    assert cliente.post(f"/api/edificios/{torre}/linea-base", json={"medicion_id": ajena["id"]}).status_code == 409
    assert cliente.post(f"/api/edificios/{torre}/linea-base", json={"medicion_id": "med-nada"}).status_code == 404

    # Con una aceptada del mismo edificio sí: verde, comparada consigo misma.
    sana = cliente.post("/api/mediciones", json=_entrada("medicion_sana.json", torre)).json()
    fijada = cliente.post(f"/api/edificios/{torre}/linea-base", json={"medicion_id": sana["id"]})
    assert fijada.status_code == 200
    edificio = fijada.json()
    assert edificio["linea_base_id"] == sana["id"]
    assert edificio["estado"]["color"] == "verde"
    assert edificio["estado"]["caida_pct"] == 0.0
    assert edificio["estado"]["calculado_con"] == {"linea_base_id": sana["id"], "medicion_id": sana["id"]}


def test_con_evento_abierto_y_sin_medir_esta_pendiente(cliente, torre):
    sana = cliente.post("/api/mediciones", json=_entrada("medicion_sana.json", torre)).json()
    assert sana["evento_id"] is None
    cliente.post(f"/api/edificios/{torre}/linea-base", json={"medicion_id": sana["id"]})
    assert cliente.get(f"/api/edificios/{torre}").json()["estado"]["color"] == "verde"

    evento = almacen.crear_evento("Sismo de prueba")
    estado = cliente.get(f"/api/edificios/{torre}").json()["estado"]
    assert estado["color"] == "gris"
    assert estado["texto"] == "Pendiente de medir tras el sismo"
    assert estado["caida_pct"] is None
    assert estado["calculado_con"] == {"linea_base_id": sana["id"], "medicion_id": None}
    # El edificio sin línea base sigue diciendo «Sin línea base», no «Pendiente».
    assert cliente.get("/api/edificios").json()[1]["estado"]["texto"] == "Sin línea base"

    # Una rechazada dentro del evento no cuenta; una aceptada sí.
    cliente.post("/api/mediciones", json=_entrada("medicion_rechazada.json", torre))
    assert cliente.get(f"/api/edificios/{torre}").json()["estado"]["texto"] == "Pendiente de medir tras el sismo"
    danada = cliente.post("/api/mediciones", json=_entrada("medicion_danada.json", torre)).json()
    assert danada["evento_id"] == evento["id"]
    assert cliente.get(f"/api/edificios/{torre}").json()["estado"]["color"] == "rojo"
