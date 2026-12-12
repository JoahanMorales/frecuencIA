"""Compensación del movimiento de la cámara y movimiento relativo entre pisos."""

import numpy as np
import pytest

from pulso.compensacion import ReferenciasInsuficientes, compensar, relativo_entre_pisos
from pulso.espectro import estimar_f0, frecuencia_dominante
from pulso.seguimiento import seguir
from pulso.sintetico import generar


def _verdad_relativa(video):
    torre = np.asarray(video.verdad["desplazamiento_pisos_px"]).T
    return np.vstack([torre[:1], np.diff(torre, axis=0)])


def _medir(video):
    seguimiento = seguir(video.cuadros, video.verdad["zonas"])
    compensado = compensar(seguimiento)
    relativo = relativo_entre_pisos(compensado["pisos_px"])
    return seguimiento, compensado, relativo


@pytest.fixture(scope="module")
def senoidal():
    video = generar(modo_camara="senoidal", semilla=21)
    return (video, *_medir(video))


def test_la_compensada_recupera_4_2_hz(senoidal):
    video, seguimiento, compensado, relativo = senoidal
    t = video.tiempos_s
    cruda = seguimiento["pisos"][-1]["desplazamiento_x_px"]
    assert abs(frecuencia_dominante(cruda, t) - 1.3) <= 0.1

    assert relativo.shape == (3, t.size)
    r = estimar_f0(relativo, t)
    assert r["suficiente"] is True
    assert r["golpes_validos"] >= 4
    assert abs(r["f0_hz"] - 4.2) <= 0.05
    # El último piso ya compensado también queda dominado por el edificio, no por la cámara.
    assert abs(frecuencia_dominante(compensado["pisos_px"][-1], t) - 4.2) <= 0.1
    # La compensación devuelve el movimiento verdadero de cada piso, no solo su frecuencia.
    error = relativo - _verdad_relativa(video)
    assert np.sqrt(np.mean(error**2)) < 0.05
    assert compensado["residuo_px"].shape == (t.size,)
    assert np.median(compensado["residuo_px"]) < 0.1
    assert compensado["referencias_usadas"] == 4


def test_la_compensada_aguanta_movimiento_aleatorio_de_camara():
    video = generar(modo_camara="aleatorio", semilla=33)
    seguimiento, compensado, relativo = _medir(video)
    t = video.tiempos_s
    cruda = seguimiento["pisos"][-1]["desplazamiento_x_px"]
    assert np.abs(cruda).max() > 2 * np.abs(video.verdad["desplazamiento_pisos_px"]).max()
    assert frecuencia_dominante(cruda, t) < 2.0, "la cruda la domina la cámara, de baja frecuencia"

    r = estimar_f0(relativo, t)
    assert r["suficiente"] is True
    assert abs(r["f0_hz"] - 4.2) <= 0.05
    error = relativo - _verdad_relativa(video)
    assert np.sqrt(np.mean(error**2)) < 0.05


def test_una_rotacion_de_camara_no_deja_residuo_en_el_movimiento_relativo():
    # Rotación pura: sin traslación de la cámara. Con la torre quieta, todo lo que se
    # mueve en la imagen es la cámara y el movimiento relativo debe quedar en cero.
    quieta = generar(
        modo_camara="senoidal", amplitud_camara_px=0.0, rotacion_camara_grados=1.0,
        golpes_s=(), duracion_s=8.0, semilla=8,
    )
    assert np.abs(quieta.verdad["camara"]["dx_px"]).max() == 0.0
    seguimiento, compensado, relativo = _medir(quieta)
    crudas = np.array([p["desplazamiento_x_px"] for p in seguimiento["pisos"]])
    # La rotación mueve cada piso distinto según su altura: restar una traslación no basta.
    assert np.abs(crudas[-1]).max() > 0.8
    assert np.abs(crudas[-1] - crudas[0]).max() > 0.5
    assert np.abs(relativo).max() < 0.06
    assert np.sqrt(np.mean(relativo**2)) < 0.02
    assert np.rad2deg(np.abs(compensado["rotacion_rad"]).max()) == pytest.approx(
        np.rad2deg(np.abs(quieta.verdad["camara"]["rot_rad"]).max()), abs=0.05
    )

    # Con golpes y la misma rotación pura, la compensada conserva 4.2 Hz.
    golpeada = generar(modo_camara="senoidal", amplitud_camara_px=0.0, rotacion_camara_grados=1.0, semilla=9)
    _, _, relativo = _medir(golpeada)
    r = estimar_f0(relativo, golpeada.tiempos_s)
    assert r["suficiente"] is True
    assert abs(r["f0_hz"] - 4.2) <= 0.05
    error = relativo - _verdad_relativa(golpeada)
    assert np.sqrt(np.mean(error**2)) < 0.05


def test_sin_tres_referencias_no_compensa(senoidal):
    video, seguimiento, _, _ = senoidal
    zonas = video.verdad["zonas"]
    dos = {"pisos": zonas["pisos"], "referencias": zonas["referencias"][:2]}
    con_dos = seguir(video.cuadros[:30], dos)
    with pytest.raises(ReferenciasInsuficientes, match="tres") as error:
        compensar(con_dos)
    assert "2" in str(error.value)

    # Cuatro marcadas pero dos perdidas: tampoco alcanza, y lo dice.
    perdidas = {**seguimiento, "referencias": [dict(r) for r in seguimiento["referencias"]]}
    for referencia in perdidas["referencias"][:2]:
        referencia["perdida"] = True
        referencia["motivo"] = "se perdieron más de 30 % de los puntos"
    with pytest.raises(ReferenciasInsuficientes, match="tres"):
        compensar(perdidas)
    # Con tres sí compensa.
    perdidas["referencias"][1]["perdida"] = False
    assert compensar(perdidas)["referencias_usadas"] == 3


def _seguimiento_de_puntos(pisos, referencias):
    def zona(puntos):
        puntos = np.asarray(puntos, dtype=float)
        vivos = np.ones(puntos.shape[1], bool)
        return {
            "puntos": puntos, "vivos": vivos, "perdida": False, "motivo": None,
            "puntos_iniciales": puntos.shape[1], "puntos_sobrevivientes": puntos.shape[1],
            "desplazamiento_x_px": (puntos[:, :, 0] - puntos[0, :, 0]).mean(axis=1),
        }
    return {"cuadros": len(pisos[0]), "pisos": [zona(p) for p in pisos], "referencias": [zona(r) for r in referencias]}


def test_el_ajuste_es_robusto_y_usa_todos_los_puntos():
    rng = np.random.default_rng(2)
    n = 50
    angulos = np.deg2rad(1.5) * np.sin(np.linspace(0, 6, n))
    traslados = np.stack([3 * np.sin(np.linspace(0, 9, n)), np.cos(np.linspace(0, 4, n)) - 1], axis=1)
    centro = np.array([160.0, 120.0])

    def camara(puntos0, extra_x=None):
        salida = np.empty((n, len(puntos0), 2))
        for k in range(n):
            c, s = np.cos(angulos[k]), np.sin(angulos[k])
            giro = np.array([[c, -s], [s, c]])
            mundo = puntos0.copy()
            if extra_x is not None:
                mundo[:, 0] += extra_x[k]
            salida[k] = (mundo - centro) @ giro.T + centro + traslados[k]
        return salida

    refs0 = [rng.uniform([x, 150], [x + 50, 200], (12, 2)) for x in (10, 260, 20)]
    refs0[2][:, 1] -= 110
    movimiento = 0.8 * np.sin(np.linspace(0, 40, n))
    movimiento[0] = 0.0
    piso0 = rng.uniform([130, 40], [190, 70], (15, 2))
    referencias = [camara(r) for r in refs0]
    # Un punto de referencia mal seguido se va 6 pixeles: el ajuste robusto no lo sigue.
    referencias[0][10:, 3, :] += 6.0
    compensado = compensar(_seguimiento_de_puntos([camara(piso0, movimiento)], referencias))
    assert np.abs(compensado["pisos_px"][0] - movimiento).max() < 0.02
    assert np.abs(compensado["rotacion_rad"] - angulos).max() < np.deg2rad(0.02)
    assert compensado["residuo_px"][0] == pytest.approx(0.0, abs=1e-6)
    # El residuo delata al punto malo, pero queda muy por debajo del de un ajuste sin pesos
    # (un punto a 8.5 px entre 36 daría cerca de 1.4 px).
    assert 0.01 < np.median(compensado["residuo_px"][10:]) < 0.2


def test_relativo_entre_pisos_resta_cada_piso_contra_el_de_abajo():
    pisos = np.array([[0.0, 1.0, 2.0], [0.0, 3.0, 5.0], [0.0, 6.0, 9.0]])
    relativo = relativo_entre_pisos(pisos)
    assert np.array_equal(relativo[0], pisos[0]), "el primero va contra la base, ya en cero"
    assert np.array_equal(relativo[1], [0.0, 2.0, 3.0])
    assert np.array_equal(relativo[2], [0.0, 3.0, 4.0])
    with pytest.raises(ValueError):
        relativo_entre_pisos(np.zeros(5))
