"""Torres con amortiguamiento alto (hasta 8 %) sin perder honestidad (PU-029).

Con el tramo del 80 % al 20 % del pico y 4 ciclos útiles, toda torre con ζ > 5.5 % se
rechazaba: con 6 % se aceptaban 9 de 20 mediciones y con 7 % o más ninguna. Estas pruebas
fijan el comportamiento nuevo y que las señales sin un edificio detrás siguen sin aceptarse.
"""

import numpy as np
import pytest

from pulso import config
from pulso.espectro import estimar_f0
from pulso.sintetico import respuesta_a_golpes, tiempos_de_cuadros

GOLPES = (1.5, 5.0, 8.5, 12.0, 15.5)
F_HZ = 4.2
SEMILLAS = range(20)
SERIES_POR_TIPO = 200


def _pulso(amortiguamiento, semilla, ruido_px=0.02, f_hz=F_HZ):
    """Cinco golpes (4.2 Hz si no se dice otra) en tres pisos, 30 cuadros por segundo con jitter."""
    rng = np.random.default_rng(semilla)
    t = tiempos_de_cuadros(20.0, 30.0, 3.0, 0.0, rng)
    base = respuesta_a_golpes(t, GOLPES, f_hz, amortiguamiento, 1.0)
    return np.stack([base / 3 + rng.normal(0.0, ruido_px, t.size) for _ in range(3)]), t


def _aceptada(r) -> bool:
    """La misma regla que `pulso.medir`: golpes suficientes y calidad sobre el umbral."""
    return bool(r["suficiente"]) and r["calidad"] >= config.CALIDAD_MINIMA


def _mediciones(amortiguamiento):
    resultados = [estimar_f0(*_pulso(amortiguamiento, 300 + s)) for s in SEMILLAS]
    return [r for r in resultados if _aceptada(r)]


@pytest.mark.parametrize("amortiguamiento", [0.06, 0.08])
def test_amortiguamiento_de_8_por_ciento_se_acepta_en_19_de_20(amortiguamiento):
    aceptadas = _mediciones(amortiguamiento)
    assert len(aceptadas) >= 19, f"ζ={amortiguamiento}: {len(aceptadas)} de 20"
    for r in aceptadas:
        error = abs(r["f0_hz"] - F_HZ)
        if amortiguamiento <= 0.06:
            assert error <= 0.05, (amortiguamiento, r["f0_hz"])
        else:
            # A ζ = 0.08 el error puede llegar a 0.08 Hz solo si la incertidumbre lo cubre.
            assert error <= 0.08, (amortiguamiento, r["f0_hz"])
            assert error <= 0.05 or error <= 2 * r["incertidumbre_hz"], (r["f0_hz"], r["incertidumbre_hz"])


@pytest.mark.parametrize("amortiguamiento", [0.02, 0.05])
def test_amortiguamiento_de_2_por_ciento_sigue_dando_error_menor_a_0_05(amortiguamiento):
    aceptadas = _mediciones(amortiguamiento)
    assert len(aceptadas) >= 19, f"ζ={amortiguamiento}: {len(aceptadas)} de 20"
    assert max(abs(r["f0_hz"] - F_HZ) for r in aceptadas) <= 0.05


@pytest.mark.parametrize(("f_hz", "amortiguamiento"), [(2.0, 0.015), (1.5, 0.02), (2.0, 0.01)])
def test_torre_de_baja_frecuencia_y_poco_amortiguamiento_no_se_rechaza(f_hz, amortiguamiento):
    # Revisión de devmoraless-1: un filtro de «la señal no decae» rechazaba estas torres reales
    # (a 2 Hz con ζ = 1.5 % daba 15 de 20; main da 20 de 20).
    resultados = [estimar_f0(*_pulso(amortiguamiento, 300 + s, f_hz=f_hz)) for s in SEMILLAS]
    aceptadas = [r for r in resultados if _aceptada(r)]
    assert len(aceptadas) >= 19, f"{f_hz} Hz, ζ={amortiguamiento}: {len(aceptadas)} de 20"
    assert max(abs(r["f0_hz"] - f_hz) for r in aceptadas) <= 0.05


def _senoide_de_camara(rng, n_t, t):
    amplitud = rng.uniform(0.3, 2.0)
    fase = rng.uniform(0, 2 * np.pi)
    ruido = rng.uniform(0.01, 0.3)
    onda = amplitud * np.sin(2 * np.pi * 1.3 * t + fase)
    return np.stack([onda + rng.normal(0.0, ruido, n_t) for _ in range(3)])


@pytest.mark.parametrize("f_base_hz", [None, 4.2])
def test_senoide_estable_de_camara_nunca_se_acepta(f_base_hz):
    falsas = []
    for k in range(SERIES_POR_TIPO):
        rng = np.random.default_rng(5000 + k)
        t = tiempos_de_cuadros(20.0, 30.0, 3.0, 0.0, rng)
        r = estimar_f0(_senoide_de_camara(rng, t.size, t), t, f_base_hz=f_base_hz)
        if _aceptada(r):
            falsas.append((k, r["f0_hz"], r["calidad"]))
        # Una calidad bajo el umbral nunca se declara suficiente (el caso de la revisión de PU-004).
        if r["calidad"] < config.CALIDAD_MINIMA:
            assert r["suficiente"] is False, (k, r["f0_hz"], r["calidad"])
            assert r["f0_hz"] is None
    assert falsas == []


@pytest.mark.parametrize("f_base_hz", [None, 4.2])
@pytest.mark.parametrize("tipo", ["ruido_blanco", "caminata_aleatoria"])
def test_ruido_y_caminata_aleatoria_nunca_se_aceptan(tipo, f_base_hz):
    falsas = []
    for k in range(SERIES_POR_TIPO):
        rng = np.random.default_rng(9000 + k)
        t = tiempos_de_cuadros(20.0, 30.0, 3.0, 0.0, rng)
        escala = rng.uniform(0.02, 0.5)
        pasos = rng.normal(0.0, escala, (3, t.size))
        series = pasos if tipo == "ruido_blanco" else np.cumsum(pasos, axis=1) * 0.2
        r = estimar_f0(series, t, f_base_hz=f_base_hz)
        if r["suficiente"] or _aceptada(r):
            falsas.append((k, r["f0_hz"], r["calidad"]))
    assert falsas == []


@pytest.mark.parametrize("amortiguamiento", [0.02, 0.05, 0.08])
def test_la_incertidumbre_cubre_el_error_real(amortiguamiento):
    aceptadas = _mediciones(amortiguamiento)
    assert len(aceptadas) >= 19
    errores = np.array([abs(r["f0_hz"] - F_HZ) for r in aceptadas])
    incertidumbres = np.array([r["incertidumbre_hz"] for r in aceptadas])
    # Ensanchar el tramo no puede dar una incertidumbre más chica de lo que el error real justifica.
    cubiertas = np.mean((errores <= 2 * incertidumbres) | (errores <= config.PISO_INCERTIDUMBRE_HZ))
    assert cubiertas >= 0.9, (amortiguamiento, errores.round(3), incertidumbres.round(3))
    # Y la incertidumbre sigue siendo la dispersión entre golpes, con su piso.
    for r in aceptadas:
        medidas = [g["f_hz"] for g in r["golpes"] if g["valido"]]
        assert r["incertidumbre_hz"] == pytest.approx(
            max(np.std(medidas, ddof=1), config.PISO_INCERTIDUMBRE_HZ), abs=1e-9
        )
