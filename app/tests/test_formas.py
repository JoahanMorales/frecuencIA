"""Formas de una medición: contornos, trayectorias y la foto de referencia (docs/formas.md)."""

import base64
import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import obtener_config
from app.main import app
from app.services import formas as servicio
from pulso.formas import contornos_de_zonas, foto_jpeg, formas_de_medicion
from pulso.sintetico import generar, parametros_caso

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


@pytest.fixture(scope="module")
def video():
    return generar(parametros_caso("sano", duracion_s=4.0, golpes_s=(1.0,)))


@pytest.fixture
def carpeta(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pulso.sqlite3"))
    obtener_config.cache_clear()
    yield tmp_path
    obtener_config.cache_clear()


@pytest.fixture
def cliente(carpeta):
    return TestClient(app)


@pytest.fixture
def de_otra_maquina(carpeta):
    # Un cliente que llega por la red: no es esta misma máquina.
    return TestClient(app, client=("203.0.113.7", 40000))


def _medicion(cliente, edificio_id: str) -> str:
    datos = json.loads((FIXTURES / "medicion_sana.json").read_text(encoding="utf-8"))
    datos.pop("id")
    datos.pop("evento_id")
    datos["edificio_id"] = edificio_id
    respuesta = cliente.post("/api/mediciones", json=datos)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


def _maqueta(cliente) -> str:
    maquetas = [e for e in cliente.get("/api/edificios").json() if e["es_maqueta"]]
    return maquetas[0]["id"]


def _edificio_real(cliente) -> str:
    respuesta = cliente.post(
        "/api/edificios",
        json={"nombre": "Edificio de prueba", "tipo_uso": "otro", "pisos": 3, "lat": 19.4, "lon": -99.1},
    )
    assert respuesta.status_code == 201, respuesta.text
    assert respuesta.json()["es_maqueta"] is False
    return respuesta.json()["id"]


def _cuerpo(video, medicion_id: str, con_foto: bool = True) -> dict:
    cuerpo = formas_de_medicion(video.cuadros, video.tiempos_s, video.verdad["zonas"])
    cuerpo["medicion_id"] = medicion_id
    cuerpo["foto"]["tomada_en"] = "2026-12-12T08:00:00Z"
    if con_foto:
        cuerpo["referencia_jpg_base64"] = base64.b64encode(foto_jpeg(video.cuadros[0])).decode("ascii")
    return cuerpo


def test_las_formas_de_una_maqueta_se_guardan_y_se_leen_con_su_foto(cliente, carpeta, video):
    medicion_id = _medicion(cliente, _maqueta(cliente))
    cuerpo = _cuerpo(video, medicion_id)
    respuesta = cliente.put("/api/nodo/formas", json=cuerpo)
    assert respuesta.status_code == 200, respuesta.text
    guardadas = servicio.Formas.model_validate(respuesta.json())
    assert guardadas.foto.disponible is True
    assert guardadas.foto.url == f"/api/mediciones/{medicion_id}/referencia.jpg"
    assert "referencia_jpg_base64" not in respuesta.json()

    leidas = cliente.get(f"/api/mediciones/{medicion_id}/formas")
    assert leidas.status_code == 200
    assert leidas.json() == respuesta.json()
    assert [c["zona_id"] for c in leidas.json()["contornos"]] == [c["zona_id"] for c in cuerpo["contornos"]]
    assert leidas.json()["contornos"][0]["puntos_px"] == cuerpo["contornos"][0]["puntos_px"]
    assert leidas.json()["trayectorias"][2]["x_px"] == cuerpo["trayectorias"][2]["x_px"]

    foto = cliente.get(f"/api/mediciones/{medicion_id}/referencia.jpg")
    assert foto.status_code == 200
    assert foto.headers["content-type"] == "image/jpeg"
    assert foto.content == base64.b64decode(cuerpo["referencia_jpg_base64"])
    assert foto.headers["cache-control"] == "no-store"


def test_la_foto_de_un_edificio_que_no_es_maqueta_no_se_guarda(cliente, carpeta, video):
    medicion_id = _medicion(cliente, _edificio_real(cliente))
    respuesta = cliente.put("/api/nodo/formas", json=_cuerpo(video, medicion_id))
    # Los números (contornos y trayectorias) sí se guardan; la imagen no.
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["foto"]["disponible"] is False
    assert respuesta.json()["foto"]["url"] is None
    assert len(respuesta.json()["contornos"]) == 7
    # Ni un byte de imagen en disco, con ningún nombre.
    archivos = [p for p in carpeta.rglob("*") if p.is_file()]
    assert not [p for p in archivos if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
    for archivo in archivos:
        datos = archivo.read_bytes()
        assert b"\xff\xd8\xff" not in datos
        assert _cuerpo(video, medicion_id)["referencia_jpg_base64"][:64].encode() not in datos
    assert cliente.get(f"/api/mediciones/{medicion_id}/referencia.jpg").status_code == 404
    assert cliente.get(f"/api/mediciones/{medicion_id}/formas").json()["foto"]["disponible"] is False


def test_la_foto_solo_se_recibe_y_se_entrega_en_la_misma_maquina(cliente, de_otra_maquina, carpeta, video):
    medicion_id = _medicion(cliente, _maqueta(cliente))
    # Un nodo remoto (por ejemplo la Jetson) no puede subir la foto: se queda en su máquina.
    rechazo = de_otra_maquina.put("/api/nodo/formas", json=_cuerpo(video, medicion_id))
    assert rechazo.status_code == 403
    assert not list(carpeta.rglob("*.jpg"))
    # Sin foto, sus contornos y trayectorias entran igual.
    sin_foto = de_otra_maquina.put("/api/nodo/formas", json=_cuerpo(video, medicion_id, con_foto=False))
    assert sin_foto.status_code == 200, sin_foto.text
    assert sin_foto.json()["foto"]["disponible"] is False
    # Y la foto que guardó el nodo local no sale a otra máquina.
    assert cliente.put("/api/nodo/formas", json=_cuerpo(video, medicion_id)).status_code == 200
    assert de_otra_maquina.get(f"/api/mediciones/{medicion_id}/referencia.jpg").status_code == 403
    assert de_otra_maquina.get(f"/api/mediciones/{medicion_id}/formas").status_code == 200


def test_otro_modelo_puede_enviar_sus_contornos(cliente, video):
    medicion_id = _medicion(cliente, _maqueta(cliente))
    cuerpo = _cuerpo(video, medicion_id, con_foto=False)
    cuerpo["modelo"] = "sam2.1-hiera-tiny"
    for contorno in cuerpo["contornos"]:
        contorno["metodo"] = "modelo"
    respuesta = cliente.put("/api/nodo/formas", json=cuerpo)
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["modelo"] == "sam2.1-hiera-tiny"


def test_rechaza_una_trayectoria_con_mas_de_diez_puntos_por_segundo(cliente, video):
    medicion_id = _medicion(cliente, _maqueta(cliente))
    cuerpo = _cuerpo(video, medicion_id, con_foto=False)
    t = [round(k / 30, 3) for k in range(60)]
    cuerpo["trayectorias"][0].update(t_s=t, x_px=[10.0] * 60, y_px=[10.0] * 60)
    respuesta = cliente.put("/api/nodo/formas", json=cuerpo)
    assert respuesta.status_code == 422
    assert "10 puntos por segundo" in respuesta.text


def test_rechaza_un_contorno_fuera_de_la_foto_o_que_no_cuadra(cliente, video):
    medicion_id = _medicion(cliente, _maqueta(cliente))
    fuera = _cuerpo(video, medicion_id, con_foto=False)
    fuera["contornos"][0]["puntos_px"][0] = [9999.0, 10.0]
    assert cliente.put("/api/nodo/formas", json=fuera).status_code == 422
    area = _cuerpo(video, medicion_id, con_foto=False)
    area["contornos"][0]["area_px2"] *= 2
    assert cliente.put("/api/nodo/formas", json=area).status_code == 422
    huerfana = _cuerpo(video, medicion_id, con_foto=False)
    huerfana["trayectorias"][0]["zona_id"] = "piso-99"
    assert cliente.put("/api/nodo/formas", json=huerfana).status_code == 422
    no_es_jpeg = _cuerpo(video, medicion_id, con_foto=False)
    no_es_jpeg["referencia_jpg_base64"] = base64.b64encode(b"esto no es una imagen").decode("ascii")
    assert cliente.put("/api/nodo/formas", json=no_es_jpeg).status_code == 422


def test_sin_medicion_o_sin_formas_responde_404(cliente, video):
    assert cliente.put("/api/nodo/formas", json=_cuerpo(video, "med-noexiste")).status_code == 404
    assert cliente.get("/api/mediciones/med-noexiste/formas").status_code == 404
    medicion_id = _medicion(cliente, _maqueta(cliente))
    assert cliente.get(f"/api/mediciones/{medicion_id}/formas").status_code == 404
    assert cliente.get(f"/api/mediciones/{medicion_id}/referencia.jpg").status_code == 404


def test_el_ejemplo_del_documento_cumple_el_contrato(cliente):
    texto = (Path(__file__).resolve().parents[2] / "docs" / "formas.md").read_text(encoding="utf-8")
    bloques = [b.split("```")[0] for b in texto.split("```json")[1:]]
    entrada = next(json.loads(b) for b in bloques if '"referencia_jpg_base64"' in b)
    salida = next(json.loads(b) for b in bloques if '"guardada_en"' in b)
    servicio.FormasEntrada.model_validate(entrada)
    servicio.Formas.model_validate(salida)
    # El ejemplo sale de una corrida real del respaldo sobre el video sintético «sano».
    video = generar(parametros_caso("sano"))
    reales = contornos_de_zonas(video.cuadros[0], video.verdad["zonas"])
    assert entrada["contornos"][0]["caja"] == reales[0]["caja"]
    assert np.allclose(entrada["contornos"][0]["puntos_px"], reales[0]["puntos_px"])
