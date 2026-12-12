"""Frecuencia por golpes: vibración libre amortiguada, no senoides estables."""

import numpy as np
import pytest

from pulso import config
from pulso.espectro import (
    detectar_golpes,
    estimar_f0,
    estimar_f_golpe,
    frecuencia_dominante,
)
from pulso.sintetico import respuesta_a_golpes, tiempos_de_cuadros

GOLPES = (1.5, 5.0, 8.5, 12.0, 15.5)


def pulso_de_prueba(
    f_hz=4.2,
    amortiguamiento=0.05,
    fps=30.0,
    golpes=GOLPES,
    duracion_s=20.0,
    jitter_ms=3.0,
    perdidos=0.0,
    ruido_px=0.02,
    amplitud_px=1.0,
    n_series=3,
    semilla=0,
):
    """Series relativas de `n_series` pisos: la misma respuesta repartida, con ruido propio."""
    rng = np.random.default_rng(semilla)
    t = tiempos_de_cuadros(duracion_s, fps, jitter_ms, perdidos, rng)
    base = respuesta_a_golpes(t, golpes, f_hz, amortiguamiento, amplitud_px)
    series = np.stack(
        [base / n_series + rng.normal(0.0, ruido_px, t.size) for _ in range(n_series)]
    )
    return series, t


@pytest.mark.parametrize("semilla", range(6))
def test_recupera_4_2_hz_de_cinco_golpes_amortiguados(semilla):
    series, t = pulso_de_prueba(semilla=semilla)
    r = estimar_f0(series, t, banda=(0.5, 12.0))
    assert r["golpes_validos"] == 5
    assert abs(r["f0_hz"] - 4.2) <= 0.05
    assert config.PISO_INCERTIDUMBRE_HZ <= r["incertidumbre_hz"] <= 0.05
    assert config.CALIDAD_MINIMA <= r["calidad"] <= 1.0
    inicios = detectar_golpes(series, t)
    assert len(inicios) == 5
    assert np.max(np.abs(np.asarray(inicios) - np.asarray(GOLPES))) <= 0.2


@pytest.mark.parametrize("semilla", range(6))
def test_recupera_la_frecuencia_con_tiempos_irregulares_y_cuadros_perdidos(semilla):
    series, t = pulso_de_prueba(jitter_ms=6.0, perdidos=0.05, semilla=100 + semilla)
    dt = np.diff(t)
    assert dt.max() > 1.8 / 30.0, "el caso debe traer cuadros perdidos"
    assert dt.std() > 0.002, "el caso debe traer tiempos irregulares"
    r = estimar_f0(series, t, banda=(0.5, 12.0))
    assert r["golpes_validos"] >= 4
    assert abs(r["f0_hz"] - 4.2) <= 0.05


def test_recupera_otras_frecuencias_y_amortiguamientos():
    for f, zeta in ((3.4, 0.05), (3.9, 0.05), (4.2, 0.02), (6.5, 0.03), (2.1, 0.04)):
        series, t = pulso_de_prueba(f_hz=f, amortiguamiento=zeta, semilla=7)
        r = estimar_f0(series, t)
        assert r["golpes_validos"] == 5, (f, zeta, r["golpes"])
        assert abs(r["f0_hz"] - f) <= 0.05, (f, zeta, r["f0_hz"])


def test_la_incertidumbre_es_la_dispersion_entre_golpes():
    por_golpe = (4.0, 4.1, 4.2, 4.3, 4.4)
    series, t = pulso_de_prueba(f_hz=por_golpe, ruido_px=0.005, semilla=3)
    r = estimar_f0(series, t)
    assert r["golpes_validos"] == 5
    medidas = [g["f_hz"] for g in r["golpes"] if g["valido"]]
    assert r["incertidumbre_hz"] == pytest.approx(np.std(medidas, ddof=1), abs=1e-9)
    assert r["incertidumbre_hz"] == pytest.approx(np.std(por_golpe, ddof=1), abs=0.03)
    assert r["f0_hz"] == pytest.approx(np.median(medidas), abs=1e-9)
    assert abs(r["f0_hz"] - 4.2) <= 0.05

    iguales, t2 = pulso_de_prueba(ruido_px=0.0, jitter_ms=0.0, semilla=3)
    r2 = estimar_f0(iguales, t2)
    assert r2["incertidumbre_hz"] == config.PISO_INCERTIDUMBRE_HZ


@pytest.mark.parametrize("semilla", range(20))
def test_ruido_puro_no_da_golpes_validos(semilla):
    rng = np.random.default_rng(1000 + semilla)
    t = tiempos_de_cuadros(20.0, 30.0, 3.0, 0.02, rng)
    series = rng.normal(0.0, 0.3, (3, t.size))
    r = estimar_f0(series, t)
    assert r["golpes_validos"] < config.GOLPES_MINIMOS
    assert r["calidad"] < config.CALIDAD_MINIMA
    assert r["f0_hz"] is None, "sin golpes suficientes no se reporta una frecuencia"
    assert r["incertidumbre_hz"] is None
    assert r["suficiente"] is False
    assert "golpes" in r["motivo"]


def test_menos_de_tres_golpes_lo_dice():
    series, t = pulso_de_prueba(golpes=(3.0, 9.0), semilla=5)
    r = estimar_f0(series, t)
    assert r["golpes_validos"] == 2
    assert r["suficiente"] is False
    assert r["f0_hz"] is None
    assert r["calidad"] < config.CALIDAD_MINIMA
    assert "golpes" in r["motivo"]


def test_menos_de_cuatro_ciclos_utiles_lo_dice():
    # Con 30 % de amortiguamiento la caída del 90 % al 10 % dura ln(9)/(2·pi·0.3) ≈ 1.2
    # ciclos, menos que CICLOS_MINIMOS (PU-029: antes 12 % con el tramo 80-20 y 4 ciclos).
    series, t = pulso_de_prueba(amortiguamiento=0.3, ruido_px=0.005, semilla=5)
    r = estimar_f0(series, t)
    assert r["golpes_validos"] < config.GOLPES_MINIMOS
    assert r["suficiente"] is False
    assert r["calidad"] < config.CALIDAD_MINIMA
    assert all(g["ciclos"] < config.CICLOS_MINIMOS for g in r["golpes"])
    assert "ciclos" in r["motivo"]


def test_la_busqueda_respeta_el_rango_de_la_linea_base():
    rng = np.random.default_rng(11)
    t = tiempos_de_cuadros(20.0, 30.0, 3.0, 0.0, rng)
    modo_1 = respuesta_a_golpes(t, GOLPES, 3.4, 0.05, 0.6)
    modo_2 = respuesta_a_golpes(t, GOLPES, 9.0, 0.02, 1.0)
    series = np.stack([modo_1 + modo_2 + rng.normal(0, 0.01, t.size) for _ in range(3)])

    libre = estimar_f0(series, t, banda=(0.5, 12.0))
    assert abs(libre["f0_hz"] - 9.0) <= 0.1
    assert libre["pico_fuera_de_rango"] is False

    acotada = estimar_f0(series, t, banda=(0.5, 12.0), f_base_hz=4.2)
    assert acotada["banda_hz"] == pytest.approx((0.5 * 4.2, 1.15 * 4.2))
    assert abs(acotada["f0_hz"] - 3.4) <= 0.05
    assert acotada["pico_fuera_de_rango"] is True
    assert abs(acotada["pico_global_hz"] - 9.0) <= 0.1
    assert acotada["calidad"] < libre["calidad"]

    limpio, t2 = pulso_de_prueba(f_hz=3.4, semilla=2)
    dentro = estimar_f0(limpio, t2, f_base_hz=4.2)
    assert abs(dentro["f0_hz"] - 3.4) <= 0.05
    assert dentro["pico_fuera_de_rango"] is False


def test_la_banda_no_pasa_de_nyquist():
    series, t = pulso_de_prueba(f_hz=2.0, fps=12.0, jitter_ms=1.0, semilla=4)
    r = estimar_f0(series, t, banda=(0.5, 12.0))
    fps_real = (t.size - 1) / (t[-1] - t[0])
    assert r["banda_hz"][1] <= fps_real / 2.0
    assert max(r["espectro"]["frecuencias_hz"]) <= fps_real / 2.0
    assert r["fps_real"] == pytest.approx(fps_real)
    assert abs(r["f0_hz"] - 2.0) <= 0.05

    acotada = estimar_f0(series, t, banda=(0.5, 12.0), f_base_hz=5.8)
    assert acotada["banda_hz"][1] <= fps_real / 2.0


def test_un_golpe_se_analiza_despues_de_una_decima_y_en_el_tramo_80_20():
    series, t = pulso_de_prueba(ruido_px=0.002, jitter_ms=0.0, semilla=1)
    g = estimar_f_golpe(series, t, inicio_s=GOLPES[1], fin_s=GOLPES[2])
    assert g["valido"] is True
    assert abs(g["f_hz"] - 4.2) <= 0.05
    assert g["tramo_s"][0] >= GOLPES[1] + 0.1
    # 90 % → 10 % de una caída exponencial dura ln(9) / (2·pi·zeta·f) segundos (PU-029).
    esperado = np.log(9.0) / (2 * np.pi * 0.05 * 4.2)
    assert g["tramo_s"][1] - g["tramo_s"][0] == pytest.approx(esperado, rel=0.15)
    assert g["ciclos"] == pytest.approx(esperado * 4.2, rel=0.15)


def test_la_senal_cruda_la_domina_la_camara_y_la_compensada_el_edificio():
    series, t = pulso_de_prueba(semilla=9)
    camara = 4.0 * np.sin(2 * np.pi * 1.3 * t)
    cruda = series.sum(axis=0) + camara
    assert abs(frecuencia_dominante(cruda, t) - 1.3) <= 0.1
    assert abs(frecuencia_dominante(series, t) - 4.2) <= 0.1


def test_los_umbrales_viven_en_config_y_el_motor_no_importa_app():
    from pathlib import Path

    for nombre in (
        "GOLPES_MINIMOS",
        "CICLOS_MINIMOS",
        "CALIDAD_MINIMA",
        "PISO_INCERTIDUMBRE_HZ",
        "FPS_MINIMO",
    ):
        assert getattr(config, nombre) > 0
    assert (config.GOLPES_MINIMOS, config.CICLOS_MINIMOS) == (3, 3.0)
    assert (config.PISO_INCERTIDUMBRE_HZ, config.FPS_MINIMO) == (0.02, 25.0)
    raiz = Path(__file__).resolve().parents[1]
    for archivo in raiz.glob("*.py"):
        texto = archivo.read_text(encoding="utf-8")
        assert "import app" not in texto and "from app" not in texto, archivo.name
