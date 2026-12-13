"""Formas: contornos de las zonas con OpenCV y la prueba de que la frecuencia no sale del borde."""

import numpy as np
import pytest

from pulso.formas import (
    METODOS,
    contorno_de_zona,
    contornos_de_zonas,
    frecuencia_por_borde,
    frecuencia_por_puntos,
    medidas_del_poligono,
    submuestrear,
    trayectorias,
)
from pulso.seguimiento import seguir
from pulso.sintetico import generar, parametros_caso


@pytest.fixture(scope="module")
def video():
    # El caso de la demo: torre a 4.2 Hz (1.5 px) y cámara que se mueve 4 px a 1.3 Hz.
    return generar(parametros_caso("sano"))


def test_contorno_de_una_zona_es_un_poligono_cerrado_dentro_de_su_caja(video):
    alto, ancho = video.cuadros[0].shape
    zonas = video.verdad["zonas"]
    for metodo in METODOS:
        for zona in zonas["pisos"] + zonas["referencias"]:
            contorno = contorno_de_zona(video.cuadros[0], zona, metodo)
            puntos = np.array(contorno["puntos_px"], float)
            caja = contorno["caja"]
            # Polígono cerrado: tres vértices o más, sin repetir el primero, y encierra área.
            assert puntos.ndim == 2 and puntos.shape[1] == 2 and len(puntos) >= 3
            assert not np.array_equal(puntos[0], puntos[-1])
            area, (cx, cy), _ = medidas_del_poligono(puntos)
            assert area > 0
            assert contorno["area_px2"] == pytest.approx(area, abs=0.1)
            assert contorno["centroide"]["x_px"] == pytest.approx(cx, abs=0.01)
            assert contorno["centroide"]["y_px"] == pytest.approx(cy, abs=0.01)
            # Todo el polígono cabe en su caja, y la caja en la foto.
            assert (puntos[:, 0] >= caja["x"]).all() and (puntos[:, 0] <= caja["x"] + caja["ancho"]).all()
            assert (puntos[:, 1] >= caja["y"]).all() and (puntos[:, 1] <= caja["y"] + caja["alto"]).all()
            assert caja["x"] >= 0 and caja["y"] >= 0
            assert caja["x"] + caja["ancho"] <= ancho and caja["y"] + caja["alto"] <= alto
            assert caja["x"] <= cx <= caja["x"] + caja["ancho"]
            assert caja["y"] <= cy <= caja["y"] + caja["alto"]
            # El contorno habla de la zona que marcó el operador, no de otra cosa.
            assert zona["x"] <= cx <= zona["x"] + zona["ancho"]
            assert zona["y"] <= cy <= zona["y"] + zona["alto"]
            assert contorno["metodo"] in METODOS


def test_el_respaldo_encuentra_la_forma_y_no_solo_devuelve_el_rectangulo(video):
    zonas = video.verdad["zonas"]
    contornos = contornos_de_zonas(video.cuadros[0], zonas)
    assert [c["zona_id"] for c in contornos] == [
        "piso-1", "piso-2", "piso-3", "referencia-1", "referencia-2", "referencia-3", "referencia-4",
    ]  # fmt: skip
    assert [c["tipo"] for c in contornos] == ["piso"] * 3 + ["referencia"] * 4
    assert [c["piso"] for c in contornos] == [1, 2, 3, None, None, None, None]
    for contorno, zona in zip(contornos, zonas["pisos"] + zonas["referencias"]):
        assert contorno["metodo"] == "grabcut"
        # Las zonas del video van 6 px por dentro del objeto: el contorno lo cubre casi todo.
        assert contorno["area_px2"] >= 0.8 * zona["ancho"] * zona["alto"]


def test_una_zona_sin_nada_que_separar_devuelve_su_rectangulo():
    liso = np.full((120, 160), 118, np.uint8)
    contorno = contorno_de_zona(liso, {"x": 40, "y": 30, "ancho": 50, "alto": 40})
    assert contorno["metodo"] == "rectangulo"
    assert contorno["caja"] == {"x": 40, "y": 30, "ancho": 49, "alto": 39}
    assert len(contorno["puntos_px"]) == 4


def test_la_trayectoria_se_guarda_submuestreada(video):
    zonas = video.verdad["zonas"]
    tiempos = video.tiempos_s
    seguimiento = seguir(video.cuadros, zonas)
    contornos = contornos_de_zonas(video.cuadros[0], zonas, "rectangulo")
    guardadas = trayectorias(seguimiento, tiempos, contornos)
    assert [g["zona_id"] for g in guardadas] == [c["zona_id"] for c in contornos]
    duracion = tiempos[-1] - tiempos[0]
    for guardada, contorno in zip(guardadas, contornos):
        t = np.array(guardada["t_s"])
        assert len(t) == len(guardada["x_px"]) == len(guardada["y_px"])
        # Como máximo 10 puntos por segundo: ningún par a menos de 0.1 s, y muchos menos que cuadros.
        assert (np.diff(t) >= 0.1 - 1e-6).all()
        assert len(t) <= 10 * duracion + 1
        assert len(t) < tiempos.size / 2
        # Sigue cubriendo toda la medición, con un punto cada 0.1 a 0.2 s.
        assert t[0] == 0.0 and t[-1] >= duracion - 0.2
        assert np.diff(t).max() <= 0.2
        # Empieza en el centroide del contorno y se mueve lo que se movieron sus puntos.
        assert guardada["x_px"][0] == pytest.approx(contorno["centroide"]["x_px"], abs=1e-3)
        assert guardada["y_px"][0] == pytest.approx(contorno["centroide"]["y_px"], abs=1e-3)
    indices = submuestrear(tiempos)
    ultimo = seguimiento["pisos"][-1]
    esperado = contornos[2]["centroide"]["x_px"] + ultimo["desplazamiento_x_px"][indices]
    assert np.allclose(guardadas[2]["x_px"], esperado, atol=2e-3)
    # La cámara se mueve 4 px: la trayectoria guardada lo refleja (es lo que se ve en la foto).
    assert np.ptp(guardadas[2]["x_px"]) > 4.0


def test_la_frecuencia_sale_de_puntos_no_del_borde(video):
    zonas = video.verdad["zonas"]
    verdad = video.verdad["f_edificio_hz"]
    puntos = frecuencia_por_puntos(video.cuadros, video.tiempos_s, zonas)
    borde = frecuencia_por_borde(video.cuadros, video.tiempos_s, zonas)
    # Seguimiento subpixel de puntos dentro del contorno: dentro de 0.05 Hz.
    assert puntos["f0_hz"] is not None
    error_puntos = abs(puntos["f0_hz"] - verdad)
    assert error_puntos <= 0.05
    # Solo el borde de la máscara: o no da frecuencia, o da una que no es la de la torre.
    error_borde = None if borde["f0_hz"] is None else abs(borde["f0_hz"] - verdad)
    assert error_borde is None or error_borde > 0.5
    assert error_borde is None or error_borde > 10 * error_puntos


def test_con_movimiento_de_tres_decimas_de_pixel_el_borde_no_mide_nada():
    # Cámara quieta y torre moviéndose 0.3 px (dentro del intervalo de la demo, 0.2 a 2 px).
    video = generar(parametros_caso("sano", amplitud_px=0.3, amplitud_camara_px=0.0, rotacion_camara_grados=0.0))
    zonas = video.verdad["zonas"]
    puntos = frecuencia_por_puntos(video.cuadros, video.tiempos_s, zonas)
    borde = frecuencia_por_borde(video.cuadros, video.tiempos_s, zonas)
    assert abs(puntos["f0_hz"] - 4.2) <= 0.05
    assert borde["f0_hz"] is None or abs(borde["f0_hz"] - 4.2) > 0.05
