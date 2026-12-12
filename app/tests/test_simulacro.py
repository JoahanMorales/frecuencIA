"""Simulacro de ciudad: edificios ficticios, rotulados y apagados por defecto (PU-018)."""

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import obtener_config
from app.main import app
from app.schemas import Edificio

DATOS = Path(__file__).resolve().parent.parent / "datos" / "simulacro.json"


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pulso.sqlite3"))
    obtener_config.cache_clear()
    yield TestClient(app)
    obtener_config.cache_clear()


def _simulados(cliente) -> list[dict]:
    return cliente.get("/api/edificios", params={"demo_data": "true"}).json()


def _historial(cliente, edificio_id: str) -> list[dict]:
    return cliente.get(f"/api/edificios/{edificio_id}").json()["mediciones"]


def test_el_simulacro_esta_apagado_por_defecto(cliente):
    assert _simulados(cliente) == []


def test_encender_carga_edificios_todos_con_demo_data(cliente):
    r = cliente.post("/api/simulacro/encender")
    assert r.status_code == 200, r.text
    simulados = _simulados(cliente)
    assert len(simulados) == 40
    assert r.json() == {"encendido": True, "edificios": 40}
    colores = []
    for e in simulados:
        assert e["demo_data"] is True and e["es_maqueta"] is False
        assert re.fullmatch(r"Edificio simulado \d\d", e["nombre"])
        assert e["linea_base_id"] is not None
        colores.append(e["estado"]["color"])
        base, posterior = _historial(cliente, e["id"])
        for m in (base, posterior):
            assert (
                m["origen"] == "sintetico"
                and m["demo_data"] is True
                and m["aceptada"] is True
            )
        # Regla empírica de IDEA.md §10: periodo ≈ 0.1 s por piso, es decir, f ≈ 10 / pisos Hz.
        assert base["f0_hz"] == pytest.approx(10 / e["pisos"], rel=0.15)
        assert base["id"] == e["linea_base_id"]
    # La mayoría queda en verde; hay también amarillos y rojos para ver la priorización.
    assert colores.count("verde") > len(colores) / 2
    assert "amarillo" in colores and "rojo" in colores
    # Encenderlo otra vez no duplica nada.
    assert cliente.post("/api/simulacro/encender").json()["edificios"] == 40
    assert len(_simulados(cliente)) == 40


def test_la_semilla_fija_da_siempre_las_mismas_frecuencias(cliente):
    def huella():
        return sorted(
            (e["nombre"], tuple(m["f0_hz"] for m in _historial(cliente, e["id"])))
            for e in _simulados(cliente)
        )

    cliente.post("/api/simulacro/encender")
    primera = huella()
    cliente.post("/api/simulacro/apagar")
    cliente.post("/api/simulacro/encender")
    assert huella() == primera


def test_apagar_no_borra_las_maquetas(cliente):
    maquetas = cliente.get("/api/edificios", params={"demo_data": "false"}).json()
    assert [m["nombre"] for m in maquetas] == ["Torre A · maqueta", "Torre B · maqueta"]
    # Una medición real de la maqueta debe sobrevivir al simulacro.
    medicion = json.loads(
        (
            Path(__file__).resolve().parent.parent / "fixtures" / "medicion_sana.json"
        ).read_text()
    )
    medicion.pop("id", None)
    medicion.pop("evento_id", None)
    medicion["edificio_id"] = maquetas[0]["id"]
    assert cliente.post("/api/mediciones", json=medicion).status_code == 201

    cliente.post("/api/simulacro/encender")
    # Con el simulacro encendido, `demo_data=false` devuelve solo las maquetas.
    assert [
        m["id"]
        for m in cliente.get("/api/edificios", params={"demo_data": "false"}).json()
    ] == [m["id"] for m in maquetas]
    r = cliente.post("/api/simulacro/apagar")
    assert r.status_code == 200 and r.json() == {"encendido": False, "edificios": 0}
    assert _simulados(cliente) == []
    despues = cliente.get("/api/edificios").json()
    assert [m["id"] for m in despues] == [m["id"] for m in maquetas]
    assert all(m["es_maqueta"] is True and m["demo_data"] is False for m in despues)
    assert len(_historial(cliente, maquetas[0]["id"])) == 1


def test_ningun_edificio_simulado_tiene_direccion(cliente):
    campos_permitidos = set(Edificio.model_fields)
    cliente.post("/api/simulacro/encender")
    for e in _simulados(cliente):
        assert set(e) <= campos_permitidos
    fuente = json.loads(DATOS.read_text(encoding="utf-8"))
    assert len(fuente) == 40
    texto = json.dumps(fuente, ensure_ascii=False).lower()
    for palabra in (
        "direccion",
        "dirección",
        "calle",
        "avenida",
        "colonia",
        "hospital de",
        "escuela ",
    ):
        assert palabra not in texto
    # Coordenadas con tres decimales (unos 100 m): puntos esquemáticos, no un inmueble.
    assert all(
        round(f["lat"], 3) == f["lat"] and round(f["lon"], 3) == f["lon"]
        for f in fuente
    )
