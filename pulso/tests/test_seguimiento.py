"""Seguimiento por zonas: Lucas-Kanade piramidal subpixel sobre el video sintético."""

import numpy as np
import pytest

from pulso.espectro import frecuencia_dominante
from pulso.seguimiento import FRACCION_MAXIMA_PERDIDA, seguir
from pulso.sintetico import generar


@pytest.fixture(scope="module")
def video_senoidal():
    return generar(modo_camara="senoidal", semilla=21)


def test_la_senal_cruda_marca_la_frecuencia_de_la_camara(video_senoidal):
    video = video_senoidal
    seguimiento = seguir(video.cuadros, video.verdad["zonas"])
    ultimo = seguimiento["pisos"][-1]
    assert ultimo["perdida"] is False
    cruda = ultimo["desplazamiento_x_px"]
    assert cruda.shape == (video.tiempos_s.size,)
    # La cámara se mueve más que la torre: la señal cruda la domina la cámara, no el edificio.
    assert np.abs(cruda).max() > 2 * np.abs(video.verdad["desplazamiento_pisos_px"]).max()
    f_cruda = frecuencia_dominante(cruda, video.tiempos_s)
    assert abs(f_cruda - 1.3) <= 0.1
    assert abs(f_cruda - video.verdad["f_edificio_hz"]) > 1.0


def test_devuelve_puntos_por_cuadro_desplazamiento_y_sobrevivientes(video_senoidal):
    video = video_senoidal
    zonas = video.verdad["zonas"]
    seguimiento = seguir(video.cuadros, zonas)
    n = video.tiempos_s.size
    assert seguimiento["cuadros"] == n
    assert len(seguimiento["pisos"]) == len(zonas["pisos"])
    assert len(seguimiento["referencias"]) == len(zonas["referencias"])
    for zona, seguida in zip(
        zonas["pisos"] + zonas["referencias"], seguimiento["pisos"] + seguimiento["referencias"]
    ):
        assert seguida["perdida"] is False and seguida["motivo"] is None
        puntos = seguida["puntos"]
        assert puntos.shape == (n, seguida["puntos_iniciales"], 2)
        assert seguida["puntos_iniciales"] >= 8
        assert seguida["puntos_sobrevivientes"] == int(seguida["vivos"].sum())
        assert seguida["puntos_sobrevivientes"] >= (1 - FRACCION_MAXIMA_PERDIDA) * seguida["puntos_iniciales"]
        # Los puntos nacen dentro del rectángulo de su zona.
        x0, y0 = puntos[0, :, 0], puntos[0, :, 1]
        assert (x0 >= zona["x"]).all() and (x0 <= zona["x"] + zona["ancho"]).all()
        assert (y0 >= zona["y"]).all() and (y0 <= zona["y"] + zona["alto"]).all()
        assert np.isfinite(puntos[:, seguida["vivos"]]).all()
        assert seguida["desplazamiento_x_px"][0] == pytest.approx(0.0, abs=1e-6)


def test_el_seguimiento_es_subpixel_con_la_camara_fija():
    video = generar(modo_camara="fija", duracion_s=5.0, golpes_s=(0.5, 2.5), semilla=4)
    seguimiento = seguir(video.cuadros, video.verdad["zonas"])
    verdad = np.asarray(video.verdad["desplazamiento_pisos_px"])
    for i, piso in enumerate(seguimiento["pisos"]):
        error = piso["desplazamiento_x_px"] - verdad[:, i]
        assert np.sqrt(np.mean(error**2)) < 0.03, f"piso {i + 1}"
    assert np.abs(verdad[:, -1]).max() > 0.5
    for referencia in seguimiento["referencias"]:
        assert np.abs(referencia["desplazamiento_x_px"]).max() < 0.1


def test_zona_sin_textura_se_marca_perdida(video_senoidal):
    video = video_senoidal
    alto, ancho = video.cuadros.shape[1:]
    # Fondo liso entre la torre y las referencias: solo hay ruido del sensor.
    piso = video.verdad["zonas"]["pisos"][0]
    lisa = {"x": piso["x"] + piso["ancho"] + 12, "y": 8, "ancho": 30, "alto": 24}
    assert lisa["x"] + lisa["ancho"] < ancho and lisa["y"] + lisa["alto"] < alto
    recorte = video.cuadros[0][lisa["y"] : lisa["y"] + lisa["alto"], lisa["x"] : lisa["x"] + lisa["ancho"]]
    assert recorte.std() < 4.0, "la zona de la prueba debe ser fondo liso"

    seguidas = seguir(video.cuadros[:60], [lisa, piso])
    sin_textura, con_textura = seguidas
    assert sin_textura["perdida"] is True
    assert "textura" in sin_textura["motivo"]
    assert np.isnan(sin_textura["desplazamiento_x_px"]).all(), "una zona perdida no reporta movimiento"
    assert con_textura["perdida"] is False and con_textura["motivo"] is None


def test_zona_que_pierde_mas_del_30_por_ciento_se_marca_perdida(video_senoidal):
    video = video_senoidal
    cuadros = video.cuadros[:40].copy()
    zona = video.verdad["zonas"]["referencias"][0]
    # A partir del cuadro 20 algo tapa más de la mitad de la zona.
    mitad = zona["x"] + int(zona["ancho"] * 0.35)
    cuadros[20:, zona["y"] - 12 : zona["y"] + zona["alto"] + 12, mitad : zona["x"] + zona["ancho"] + 12] = 118
    (seguida,) = seguir(cuadros, [zona])
    assert seguida["puntos_iniciales"] >= 8
    perdidos = 1 - seguida["puntos_sobrevivientes"] / seguida["puntos_iniciales"]
    assert perdidos > FRACCION_MAXIMA_PERDIDA
    assert seguida["perdida"] is True
    assert "puntos" in seguida["motivo"]


def test_zonas_invalidas_se_rechazan(video_senoidal):
    cuadros = video_senoidal.cuadros[:5]
    with pytest.raises(ValueError, match="fuera del cuadro"):
        seguir(cuadros, [{"x": 300, "y": 10, "ancho": 60, "alto": 20}])
    with pytest.raises(ValueError, match="cuadros"):
        seguir(cuadros[:1], [{"x": 10, "y": 10, "ancho": 60, "alto": 20}])
