"""El motor dice si la cámara vibró y decide: no corregir, compensar o anular (PU-035)."""

import json

import numpy as np
import pytest

from pulso import config
from pulso.compensacion import relativo_entre_pisos
from pulso.espectro import estimar_f0
from pulso.medir import medir, medir_seguimiento
from pulso.seguimiento import seguir
from pulso.sintetico import generar, parametros_caso, tiempos_de_cuadros

CAMPOS_CAMARA = {"movimiento_px", "rotacion_grados", "residuo_px", "f_camara_hz", "decision", "explicacion"}
SERIES_SOLO_CAMARA = 200
# Ruido de seguimiento por punto y por eje (px). Con la cámara fija el residuo del ajuste
# (distancia RMS de los puntos de referencia) fue de 0.019 a 0.048 px en el video sintético.
RUIDO_PUNTO_PX = 0.02


def _medir(video, **opciones):
    return medir(list(zip(video.cuadros, video.tiempos_s)), video.verdad["zonas"], **opciones)


def _camara(resultado):
    camara = resultado.get("camara")
    assert camara is not None, "la medición no trae el bloque `camara`"
    assert set(camara) == CAMPOS_CAMARA
    assert isinstance(camara["explicacion"], str) and camara["explicacion"].strip()
    json.dumps(camara)
    return camara


def test_camara_quieta_no_corrige_nada():
    video = generar(parametros_caso("sano", modo_camara="fija", semilla=51))
    r = _medir(video)
    camara = _camara(r)
    assert camara["decision"] == "quieta"
    assert camara["movimiento_px"] < config.CAMARA_QUIETA_PX
    assert camara["rotacion_grados"] < config.CAMARA_QUIETA_GRADOS
    assert camara["f_camara_hz"] is None, "una cámara quieta no tiene frecuencia propia"
    assert "no se movió" in camara["explicacion"]
    assert r["aceptada"] is True, r["motivo_rechazo"]
    assert abs(r["f0_hz"] - 4.2) <= 0.05
    # No se corrige nada: la frecuencia es exactamente la de los pisos sin tocar.
    seguimiento = seguir(video.cuadros, video.verdad["zonas"])
    crudo = np.array([np.asarray(p["desplazamiento_x_px"], float) for p in seguimiento["pisos"]])
    sin_tocar = estimar_f0(relativo_entre_pisos(crudo - crudo[:, :1]), video.tiempos_s)
    assert r["f0_hz"] == round(sin_tocar["f0_hz"], 3)
    assert r["incertidumbre_hz"] == round(sin_tocar["incertidumbre_hz"], 3)


def test_camara_y_torre_vibran_se_compensa():
    video = generar(parametros_caso("sano", modo_camara="senoidal", f_camara_hz=1.3, semilla=52))
    r = _medir(video)
    camara = _camara(r)
    assert camara["decision"] == "compensada"
    # La cámara se movió de verdad: 4 px de amplitud son unos 2.8 px RMS, y giró 0.3 grados.
    assert camara["movimiento_px"] > 100 * config.CAMARA_QUIETA_PX
    assert 0.2 <= camara["rotacion_grados"] <= 0.6
    assert abs(camara["f_camara_hz"] - 1.3) <= 0.05
    assert camara["residuo_px"] < config.RESIDUO_MAXIMO_PX / 5
    assert "se corrigió" in camara["explicacion"]
    assert r["aceptada"] is True, r["motivo_rechazo"]
    assert abs(r["f0_hz"] - 4.2) <= 0.05
    # Sin compensar, lo que se vería es la cámara.
    assert abs(r["f0_cruda_hz"] - 1.3) <= 0.15


@pytest.mark.parametrize(
    ("f_camara_hz", "f_base_hz"), [(3.95, None), (4.2, None), (4.45, None), (4.0, 4.2)]
)
def test_camara_en_la_banda_de_la_torre_se_anula(f_camara_hz, f_base_hz):
    # Torre a 4.2 Hz con 1.5 px; cámara a menos de 0.3 Hz de ella y con la misma amplitud.
    assert abs(f_camara_hz - 4.2) < 0.3
    video = generar(
        parametros_caso("sano", modo_camara="senoidal", f_camara_hz=f_camara_hz, amplitud_camara_px=1.5, semilla=53)
    )
    r = _medir(video, f_base_hz=f_base_hz)
    camara = _camara(r)
    assert camara["decision"] == "anulada"
    assert r["aceptada"] is False
    # Nunca se entrega una frecuencia: ni la del edificio ni la de cada piso.
    assert r["f0_hz"] is None and r["incertidumbre_hz"] is None
    assert all(p["f_hz"] is None for p in r["por_piso"])
    motivo = r["motivo_rechazo"]
    assert isinstance(motivo, str)
    for palabra in ("cámara", "torre", "repita la medición"):
        assert palabra in motivo, motivo
    assert len(motivo) < 300 and "razon" not in motivo and "RMS" not in motivo
    assert "anulada" in camara["explicacion"]
    # El residuo es pequeño: lo que anula no es un mal ajuste, es que no se pueden separar.
    assert camara["residuo_px"] < config.RESIDUO_MAXIMO_PX
    assert abs(camara["f_camara_hz"] - f_camara_hz) <= 0.05


def _zona_de_puntos(puntos):
    vivos = np.ones(puntos.shape[1], bool)
    return {
        "puntos": puntos, "vivos": vivos, "perdida": False, "motivo": None,
        "puntos_iniciales": puntos.shape[1], "puntos_sobrevivientes": puntos.shape[1],
        "desplazamiento_x_px": (puntos[:, :, 0] - puntos[0, :, 0]).mean(axis=1),
    }


def _seguimiento_solo_camara(rng, t):
    """Puntos de una torre quieta y cuatro referencias, vistos por una cámara que vibra.

    La cámara se traslada (0.3 a 4 px) y gira (hasta 0.4 grados) a una frecuencia al azar
    entre 0.7 y 6 Hz, a veces con una segunda componente; cada punto lleva el ruido del
    seguimiento. La torre no se mueve.
    """
    centro = np.array([160.0, 120.0])
    f = rng.uniform(0.7, 6.0)
    fase = rng.uniform(0, 2 * np.pi, 3)
    amplitud = rng.uniform(0.3, 4.0)
    giro = np.deg2rad(rng.uniform(0.0, 0.4)) * np.sin(2 * np.pi * f * t + fase[1])
    dx = amplitud * np.sin(2 * np.pi * f * t + fase[0])
    dy = 0.4 * amplitud * np.sin(2 * np.pi * f * t + fase[2])
    if rng.random() < 0.5:
        f2 = rng.uniform(0.7, 6.0)
        dx = dx + rng.uniform(0.2, 1.0) * amplitud * np.sin(2 * np.pi * f2 * t + rng.uniform(0, 2 * np.pi))

    def visto(puntos0):
        c, s = np.cos(giro)[:, None], np.sin(giro)[:, None]
        x, y = (puntos0 - centro).T
        salida = np.stack(
            [c * x - s * y + centro[0] + dx[:, None], s * x + c * y + centro[1] + dy[:, None]], axis=2
        )
        salida += rng.normal(0.0, RUIDO_PUNTO_PX, salida.shape)
        salida[0] = puntos0
        return salida

    referencias = [rng.uniform([x, y], [x + 40, y + 30], (10, 2)) for x, y in ((16, 170), (264, 170), (16, 60), (264, 60))]
    pisos = [rng.uniform([125, y], [195, y + 35], (12, 2)) for y in (150, 95, 40)]
    return {
        "cuadros": t.size,
        "pisos": [_zona_de_puntos(visto(p)) for p in pisos],
        "referencias": [_zona_de_puntos(visto(r)) for r in referencias],
    }


def test_solo_vibra_la_camara_no_se_acepta():
    aceptadas, decisiones = [], {}
    for k in range(SERIES_SOLO_CAMARA):
        rng = np.random.default_rng(7000 + k)
        t = tiempos_de_cuadros(20.0, 30.0, 3.0, 0.0, rng)
        f_base_hz = None if k % 2 == 0 else 4.2
        r = medir_seguimiento(_seguimiento_solo_camara(rng, t), t, f_base_hz=f_base_hz)
        camara = _camara(r)
        decisiones[camara["decision"]] = decisiones.get(camara["decision"], 0) + 1
        assert camara["decision"] in ("compensada", "anulada"), (k, camara)
        if r["aceptada"] or r["f0_hz"] is not None:
            aceptadas.append((k, r["f0_hz"], r["calidad"], camara["decision"]))
        assert r["motivo_rechazo"], k
    assert aceptadas == []
    assert sum(decisiones.values()) == SERIES_SOLO_CAMARA
    # Y con el video completo (imagen, seguimiento y compensación de verdad), torre sin golpear.
    for f_camara_hz in (1.3, 4.0):
        video = generar(parametros_caso("sano", golpes_s=(), f_camara_hz=f_camara_hz, semilla=54))
        r = _medir(video)
        assert _camara(r)["decision"] in ("compensada", "anulada")
        assert r["aceptada"] is False and r["f0_hz"] is None, (f_camara_hz, r["f0_hz"])
