"""Validación contra un acelerómetro: valor de referencia o CSV de phyphox (docs/CONTRATO.md)."""

import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import obtener_config
from app.main import app
from pulso.sintetico import respuesta_a_golpes

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
ENCABEZADO = (
    '"Time (s)","Acceleration x (m/s^2)","Acceleration y (m/s^2)",'
    '"Acceleration z (m/s^2)","Absolute acceleration (m/s^2)"'
)


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pulso.sqlite3"))
    obtener_config.cache_clear()
    yield TestClient(app)
    obtener_config.cache_clear()


def _csv_de_4_18_hz(f_hz: float = 4.18, separador: str = ",") -> str:
    """Lo que exporta phyphox: golpecitos con oscilación libre amortiguada a 4.18 Hz, 50 Hz de muestreo."""
    rng = np.random.default_rng(7)
    t = np.arange(0, 20, 0.02)
    x = 0.8 * respuesta_a_golpes(t, (1.5, 5.0, 8.5, 12.0, 15.5), f_hz, 0.05)
    y = 0.02 * rng.standard_normal(t.size)
    z = 9.81 + 0.02 * rng.standard_normal(t.size)
    absoluta = np.sqrt(x**2 + y**2 + z**2)
    filas = [ENCABEZADO.replace(",", separador)]
    filas += [
        separador.join(f"{v:.5f}" for v in fila) for fila in zip(t, x, y, z, absoluta)
    ]
    return "\n".join(filas) + "\n"


def _medicion(cliente, edificio_id: str, f0_hz: float, tomada_en: str) -> dict:
    datos = json.loads((FIXTURES / "medicion_sana.json").read_text(encoding="utf-8"))
    datos.pop("id", None)
    datos.pop("evento_id", None)
    datos.update(edificio_id=edificio_id, f0_hz=f0_hz, tomada_en=tomada_en)
    r = cliente.post("/api/mediciones", json=datos)
    assert r.status_code == 201, r.text
    return r.json()


def _edificio(cliente) -> str:
    return cliente.get("/api/edificios").json()[0]["id"]


def test_un_csv_de_4_18_hz_se_compara_con_la_camara(cliente):
    edificio = _edificio(cliente)
    camara = _medicion(cliente, edificio, 4.2, "2026-12-12T08:00:00Z")
    r = cliente.post(
        f"/api/edificios/{edificio}/referencias",
        json={
            "instrumento": "phyphox en el celular",
            "csv_texto": _csv_de_4_18_hz(),
            "tomada_en": "2026-12-12T08:01:00Z",
        },
    )
    assert r.status_code == 201, r.text
    ref = r.json()
    assert abs(ref["f0_hz"] - 4.18) <= 0.05
    assert ref["medicion_id"] == camara["id"]

    (comparada,) = cliente.get(f"/api/edificios/{edificio}/referencias").json()
    assert comparada["id"] == ref["id"]
    assert comparada["f0_camara_hz"] == 4.2
    assert comparada["diferencia_hz"] == pytest.approx(4.2 - ref["f0_hz"], abs=0.001)
    assert comparada["diferencia_pct"] == pytest.approx(
        100 * abs(4.2 - ref["f0_hz"]) / ref["f0_hz"], abs=0.06
    )
    assert comparada["diferencia_pct"] < 2.0


def test_un_csv_con_punto_y_coma_tambien_se_lee(cliente):
    edificio = _edificio(cliente)
    r = cliente.post(
        f"/api/edificios/{edificio}/referencias",
        json={"instrumento": "phyphox", "csv_texto": _csv_de_4_18_hz(separador=";")},
    )
    assert r.status_code == 201, r.text
    assert abs(r.json()["f0_hz"] - 4.18) <= 0.05


def test_un_valor_directo_se_guarda_tal_cual(cliente):
    edificio = _edificio(cliente)
    r = cliente.post(
        f"/api/edificios/{edificio}/referencias",
        json={
            "instrumento": "acelerómetro",
            "f0_hz": 4.18,
            "tomada_en": "2026-12-12T08:01:00Z",
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["f0_hz"] == 4.18
    assert r.json()["medicion_id"] is None  # no hay medición por cámara


def test_sin_medicion_cercana_la_comparacion_es_nula(cliente):
    edificio = _edificio(cliente)
    _medicion(cliente, edificio, 4.2, "2026-12-12T08:00:00Z")
    r = cliente.post(
        f"/api/edificios/{edificio}/referencias",
        json={
            "instrumento": "acelerómetro",
            "f0_hz": 4.18,
            "tomada_en": "2026-12-12T08:11:00Z",
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["medicion_id"] is None
    (comparada,) = cliente.get(f"/api/edificios/{edificio}/referencias").json()
    assert comparada["medicion_id"] is None
    assert comparada["f0_camara_hz"] is None
    assert comparada["diferencia_hz"] is None
    assert comparada["diferencia_pct"] is None


def test_csv_sin_columnas_responde_422(cliente):
    edificio = _edificio(cliente)
    r = cliente.post(
        f"/api/edificios/{edificio}/referencias",
        json={"instrumento": "phyphox", "csv_texto": "uno,dos\n1,2\n3,4\n"},
    )
    assert r.status_code == 422
    assert "columna" in r.json()["detail"]


def test_un_csv_con_solo_aceleracion_absoluta_no_sirve(cliente):
    edificio = _edificio(cliente)
    r = cliente.post(
        f"/api/edificios/{edificio}/referencias",
        json={
            "instrumento": "phyphox",
            "csv_texto": '"Time (s)","Absolute acceleration (m/s^2)"\n0,9.8\n0.02,9.81\n',
        },
    )
    assert r.status_code == 422
    assert "absoluta" in r.json()["detail"]


def test_un_edificio_inexistente_responde_404(cliente):
    r = cliente.get("/api/edificios/no-existe/referencias")
    assert r.status_code == 404
    r = cliente.post(
        "/api/edificios/no-existe/referencias", json={"instrumento": "x", "f0_hz": 4.0}
    )
    assert r.status_code == 404
