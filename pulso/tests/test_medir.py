"""De un video a una medición completa, con calidad y motivo de rechazo."""

import json

import numpy as np
import pytest

from pulso.medir import medir
from pulso.sintetico import generar, parametros_caso
from pulso.zonas import cargar, guardar, validar

CAMPOS = {
    "f0_hz", "incertidumbre_hz", "calidad", "golpes_validos", "aceptada", "motivo_rechazo",
    "f0_cruda_hz", "fps_real", "jitter_ms", "duracion_s", "por_piso", "espectro",
}


def _fuente(video):
    """Lo que entrega `pulso.captura.abrir_fuente`: pares (cuadro_gris, t_segundos)."""
    return list(zip(video.cuadros, video.tiempos_s))


def _medir(video, **opciones):
    return medir(_fuente(video), video.verdad["zonas"], **opciones)


@pytest.fixture(scope="module")
def sano():
    video = generar(parametros_caso("sano", modo_camara="senoidal", semilla=31))
    return video, _medir(video)


def test_video_sano_da_4_2_hz_aceptada(sano):
    _, r = sano
    assert r["aceptada"] is True, r["motivo_rechazo"]
    assert r["motivo_rechazo"] is None
    assert abs(r["f0_hz"] - 4.2) <= 0.05
    assert r["golpes_validos"] >= 3
    assert 0.5 <= r["calidad"] <= 1.0
    # La señal cruda del último piso la domina la cámara (1.3 Hz), no el edificio.
    assert abs(r["f0_cruda_hz"] - 1.3) <= 0.15


def test_video_danado_da_3_4_hz_aceptada():
    video = generar(parametros_caso("rojo", modo_camara="senoidal", semilla=32))
    r = _medir(video, f_base_hz=4.2)
    assert r["aceptada"] is True, r["motivo_rechazo"]
    assert abs(r["f0_hz"] - 3.4) <= 0.05


def test_video_amarillo_da_3_9_hz_aceptada():
    video = generar(parametros_caso("amarillo", modo_camara="senoidal", semilla=33))
    r = _medir(video, f_base_hz=4.2)
    assert r["aceptada"] is True, r["motivo_rechazo"]
    assert abs(r["f0_hz"] - 3.9) <= 0.05


def test_mover_la_camara_no_rechaza_la_medicion():
    video = generar(parametros_caso("sano", modo_camara="aleatorio", semilla=34))
    r = _medir(video)
    assert r["aceptada"] is True, r["motivo_rechazo"]
    assert abs(r["f0_hz"] - 4.2) <= 0.05


def test_un_solo_golpe_se_rechaza_con_motivo():
    video = generar(parametros_caso("sano", golpes_s=(5.0,), fraccion_perdidos=0.0, semilla=35))
    r = _medir(video)
    assert r["aceptada"] is False
    assert r["golpes_validos"] < 3
    assert r["f0_hz"] is None
    assert isinstance(r["motivo_rechazo"], str) and "golpe" in r["motivo_rechazo"]


def test_el_resultado_tiene_los_campos_del_contrato(sano):
    video, r = sano
    assert CAMPOS <= set(r)
    assert r["fps_real"] > 25 and r["jitter_ms"] >= 0
    assert abs(r["duracion_s"] - 20.0) <= 0.5
    assert [p["piso"] for p in r["por_piso"]] == [1, 2, 3]
    for p in r["por_piso"]:
        assert set(p) == {"piso", "f_hz", "amplitud_px"}
    # Más arriba, más movimiento relativo no tiene por qué crecer, pero sí es positivo.
    assert all(p["amplitud_px"] > 0 for p in r["por_piso"])
    e = r["espectro"]
    assert set(e) == {"frecuencias_hz", "cruda", "compensada"}
    assert 0 < len(e["frecuencias_hz"]) <= 256
    assert len(e["cruda"]) == len(e["compensada"]) == len(e["frecuencias_hz"])
    # El pico de la compensada está en el edificio; el de la cruda, en la cámara.
    f = np.asarray(e["frecuencias_hz"])
    assert abs(f[int(np.argmax(e["compensada"]))] - 4.2) <= 0.15
    assert abs(f[int(np.argmax(e["cruda"]))] - 1.3) <= 0.15
    json.dumps(r)  # solo tipos de JSON


def test_zonas_con_menos_de_tres_referencias_no_validan():
    zonas = {
        "pisos": [{"n": 1, "x": 10, "y": 10, "ancho": 40, "alto": 20}],
        "referencias": [{"x": 100, "y": 10, "ancho": 40, "alto": 20}] * 2,
    }
    with pytest.raises(ValueError, match="tres"):
        validar(zonas, 320, 240)
    with pytest.raises(ValueError, match="tres"):
        medir([], zonas)


def test_zonas_se_guardan_y_se_cargan_iguales(tmp_path):
    video = generar(parametros_caso("sano"), duracion_s=2.0, golpes_s=(0.5,))
    zonas = video.verdad["zonas"]
    ruta = tmp_path / "zonas.json"
    guardar(zonas, ruta)
    assert cargar(ruta) == zonas
    alto, ancho = video.cuadros.shape[1:]
    validar(zonas, ancho, alto)
    fuera = {**zonas, "pisos": [{**zonas["pisos"][0], "x": ancho - 5}]}
    with pytest.raises(ValueError, match="cuadro"):
        validar(fuera, ancho, alto)


def test_al_progreso_recibe_la_forma_prometida():
    video = generar(parametros_caso("sano", semilla=36), duracion_s=8.0, golpes_s=(1.0, 4.0))
    avances = []
    medir(_fuente(video), video.verdad["zonas"], duracion_s=8, al_progreso=avances.append)
    assert len(avances) >= 3
    ultimo = avances[-1]
    assert set(ultimo) == {"t_s", "por_piso_px", "cruda_px", "golpes_detectados", "restante_s"}
    assert len(ultimo["por_piso_px"]) == 3
    assert ultimo["restante_s"] <= 1.0
    assert [a["t_s"] for a in avances] == sorted(a["t_s"] for a in avances)


def test_menos_de_25_cuadros_por_segundo_se_rechaza_con_motivo():
    video = generar(parametros_caso("sano", fps=20.0, duracion_s=10.0, golpes_s=(1.0, 4.0, 7.0), semilla=37))
    r = _medir(video, duracion_s=10)
    assert r["aceptada"] is False
    assert "cuadros por segundo" in r["motivo_rechazo"]
    assert r["f0_hz"] is None
