"""El video sintético se parece a la demo real y trae la verdad para validar."""

import cv2
import numpy as np
import pytest

from pulso.sintetico import (
    ParametrosSinteticos,
    escribir_video,
    generar,
    parametros_caso,
    respuesta_a_golpes,
)

CORTO = {"duracion_s": 4.0, "golpes_s": (0.5, 2.2)}


def _pico_hz(senal, t, fps):
    rejilla = np.arange(t[0], t[-1], 1.0 / fps)
    x = np.interp(rejilla, t, senal)
    x = (x - x.mean()) * np.hanning(x.size)
    potencia = np.abs(np.fft.rfft(x, 16384)) ** 2
    return np.fft.rfftfreq(16384, 1.0 / fps)[np.argmax(potencia)]


def test_el_video_sintetico_trae_la_verdad_de_zonas_golpes_y_frecuencias():
    video = generar(**CORTO)
    v = video.verdad
    n, alto, ancho = video.cuadros.shape
    assert video.cuadros.dtype == np.uint8
    assert n == video.tiempos_s.size > 100
    assert (alto, ancho) == (240, 320)

    assert v["f_edificio_hz"] == 4.2
    assert v["f_camara_hz"] == 1.3
    assert list(v["golpes_s"]) == [0.5, 2.2]
    assert v["origen"] == "sintetico" and v["demo_data"] is True

    pisos, referencias = v["zonas"]["pisos"], v["zonas"]["referencias"]
    assert [p["n"] for p in pisos] == [1, 2, 3]
    assert len(referencias) >= 3
    for zona in pisos + referencias:
        assert 0 <= zona["x"] and zona["x"] + zona["ancho"] <= ancho
        assert 0 <= zona["y"] and zona["y"] + zona["alto"] <= alto
        recorte = video.cuadros[0][
            zona["y"] : zona["y"] + zona["alto"], zona["x"] : zona["x"] + zona["ancho"]
        ]
        esquinas = cv2.goodFeaturesToTrack(recorte, 50, 0.05, 3)
        assert esquinas is not None and len(esquinas) >= 8, "zona sin textura que seguir"
    centro = ancho / 2
    assert any(r["x"] + r["ancho"] < centro for r in referencias)
    assert any(r["x"] > centro for r in referencias)
    assert pisos[2]["y"] < pisos[0]["y"], "el piso 1 es el de abajo"

    # La verdad del movimiento: la torre vibra a f_edificio y la cámara se mueve más.
    torre = np.asarray(v["desplazamiento_pisos_px"])
    assert torre.shape == (n, 3)
    assert 0.2 <= np.abs(torre[:, 2]).max() <= 2.0
    assert np.abs(torre[:, 0]).max() < np.abs(torre[:, 2]).max()
    assert abs(_pico_hz(torre[:, 2], video.tiempos_s, 30.0) - 4.2) <= 0.1
    camara = np.asarray(v["camara"]["dx_px"])
    assert np.abs(camara).max() > np.abs(torre).max()
    assert abs(_pico_hz(camara, video.tiempos_s, 30.0) - 1.3) <= 0.1
    assert np.abs(np.asarray(v["camara"]["rot_rad"])).max() > 0


def test_los_tiempos_son_irregulares_y_hay_cuadros_perdidos():
    video = generar(duracion_s=6.0, golpes_s=(1.0,), jitter_ms=4.0, fraccion_perdidos=0.05)
    dt = np.diff(video.tiempos_s)
    assert (dt > 0).all()
    assert dt.std() > 0.002
    assert dt.max() > 1.8 / 30.0
    assert video.verdad["cuadros_perdidos"] > 0
    assert video.tiempos_s.size == 180 - video.verdad["cuadros_perdidos"]


def test_la_torre_responde_con_oscilacion_libre_amortiguada():
    t = np.arange(0, 6, 1 / 200)
    x = respuesta_a_golpes(t, (1.0,), 4.2, 0.05, 1.0)
    assert np.all(x[t < 1.0] == 0.0), "antes del golpe la torre está quieta"
    pico = np.abs(x).max()
    assert pico == pytest.approx(1.0, rel=0.1)
    # La envolvente cae como exp(-2·pi·zeta·f·t): tras un segundo queda ~27 %.
    cola = np.abs(x[(t > 2.0) & (t < 2.3)]).max()
    assert cola / pico == pytest.approx(np.exp(-2 * np.pi * 0.05 * 4.2 * 1.0), rel=0.2)
    assert np.abs(x[t > 5.0]).max() < 0.01 * pico


def test_el_flujo_optico_sigue_las_marcas_con_error_subpixel():
    video = generar(modo_camara="fija", amplitud_px=1.0, **CORTO)
    piso = video.verdad["zonas"]["pisos"][2]
    mascara = np.zeros_like(video.cuadros[0])
    mascara[piso["y"] : piso["y"] + piso["alto"], piso["x"] : piso["x"] + piso["ancho"]] = 255
    p0 = cv2.goodFeaturesToTrack(video.cuadros[0], 40, 0.05, 3, mask=mascara)
    medido = []
    for cuadro in video.cuadros:
        p1, ok, _ = cv2.calcOpticalFlowPyrLK(
            video.cuadros[0], cuadro, p0, None, winSize=(21, 21), maxLevel=2
        )
        medido.append(np.mean((p1 - p0)[ok.ravel() == 1, 0, 0]))
    verdad = np.asarray(video.verdad["desplazamiento_pisos_px"])[:, 2]
    error = np.asarray(medido) - verdad
    assert np.sqrt(np.mean(error**2)) < 0.02
    assert np.abs(verdad).max() > 0.5


def test_camara_aleatoria_de_baja_frecuencia_y_modos_validos():
    video = generar(modo_camara="aleatorio", duracion_s=8.0, golpes_s=(1.0, 4.5))
    v = video.verdad
    assert v["f_camara_hz"] is None
    camara = np.asarray(v["camara"]["dx_px"])
    assert np.abs(camara).max() > np.abs(np.asarray(v["desplazamiento_pisos_px"])).max()
    assert _pico_hz(camara, video.tiempos_s, 30.0) < 2.0
    with pytest.raises(ValueError, match="modo de cámara"):
        generar(modo_camara="otro", **CORTO)
    with pytest.raises(ValueError, match="amortiguamiento"):
        generar(amortiguamiento=0.5, **CORTO)
    with pytest.raises(ValueError, match="amplitud"):
        generar(amplitud_px=10.0, **CORTO)


def test_misma_semilla_mismo_video_y_casos_de_la_validacion():
    a = generar(semilla=5, **CORTO)
    b = generar(semilla=5, **CORTO)
    assert np.array_equal(a.cuadros, b.cuadros)
    assert np.array_equal(a.tiempos_s, b.tiempos_s)
    assert parametros_caso("sano").f_edificio_hz == 4.2
    assert parametros_caso("amarillo").f_edificio_hz == 3.9
    assert parametros_caso("rojo").f_edificio_hz == 3.4
    assert parametros_caso("rojo", modo_camara="aleatorio").modo_camara == "aleatorio"
    assert isinstance(parametros_caso("sano"), ParametrosSinteticos)


def test_escribe_un_mp4_y_su_csv_de_tiempos(tmp_path):
    video = generar(duracion_s=2.0, golpes_s=(0.5,))
    ruta_video, ruta_csv = escribir_video(video, tmp_path / "torre.mp4")
    assert ruta_video.exists() and ruta_video.stat().st_size > 0
    assert ruta_csv == tmp_path / "torre.tiempos.csv"
    lineas = ruta_csv.read_text(encoding="utf-8").strip().splitlines()
    assert lineas[0] == "cuadro,t_s"
    assert len(lineas) == 1 + video.tiempos_s.size
    tiempos = np.array([float(fila.split(",")[1]) for fila in lineas[1:]])
    assert np.allclose(tiempos, video.tiempos_s, atol=1e-6)
    captura = cv2.VideoCapture(str(ruta_video))
    assert int(captura.get(cv2.CAP_PROP_FRAME_COUNT)) == video.tiempos_s.size
    captura.release()
