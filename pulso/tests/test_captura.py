"""Pruebas de la fuente de cuadros. Ninguna abre una cámara física:
usan un .mp4 temporal escrito con OpenCV o una captura falsa en memoria."""

import time
from pathlib import Path

import cv2
import numpy as np
import pytest

from pulso import captura
from pulso.captura import ErrorCaptura, abrir_fuente, ruta_tiempos

ANCHO, ALTO = 160, 120


def _cuadro(i: int) -> np.ndarray:
    """Cuadro BGR con textura determinista que se desplaza un poco en cada paso."""
    rng = np.random.default_rng(7)
    base = rng.integers(0, 255, size=(ALTO, ANCHO), dtype=np.uint8)
    base = cv2.GaussianBlur(base, (0, 0), 3)
    gris = np.roll(base, i % 5, axis=1)
    return cv2.cvtColor(gris, cv2.COLOR_GRAY2BGR)


def escribir_video(ruta: Path, cuadros: int = 60, fps: float = 30.0) -> Path:
    escritor = cv2.VideoWriter(
        str(ruta), cv2.VideoWriter_fourcc(*"mp4v"), fps, (ANCHO, ALTO)
    )
    assert escritor.isOpened(), "OpenCV no pudo crear el video temporal"
    for i in range(cuadros):
        escritor.write(_cuadro(i))
    escritor.release()
    return ruta


def escribir_csv(ruta_video: Path, tiempos) -> Path:
    destino = ruta_tiempos(ruta_video)
    lineas = ["cuadro,t_s"] + [f"{i},{t:.6f}" for i, t in enumerate(tiempos)]
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return destino


def tiempos_alternados(cuadros: int = 60) -> list:
    """Intervalos de 15 ms y 25 ms alternados: media 20 ms (50 cuadros/s), desviación 5 ms."""
    tiempos, t = [], 0.0
    for i in range(cuadros):
        tiempos.append(t)
        t += 0.015 if i % 2 == 0 else 0.025
    return tiempos


# --- Pruebas con nombre fijado por la tarea -------------------------------------------


def test_lee_un_archivo_y_entrega_tiempos_crecientes(tmp_path):
    video = escribir_video(tmp_path / "torre.mp4", cuadros=60, fps=30.0)
    with abrir_fuente(archivo=video) as fuente:
        entregas = list(fuente)
        assert fuente.origen_tiempos == "contenedor"
        assert fuente.tiempos_medidos is True
    assert len(entregas) == 60
    for gris, t in entregas:
        assert gris.dtype == np.uint8
        assert gris.shape == (ALTO, ANCHO)
        assert isinstance(t, float)
    tiempos = [t for _, t in entregas]
    assert all(b > a for a, b in zip(tiempos, tiempos[1:]))
    assert tiempos[-1] - tiempos[0] == pytest.approx(59 / 30.0, abs=0.01)


def test_el_csv_de_tiempos_manda_sobre_el_contenedor(tmp_path):
    video = escribir_video(tmp_path / "torre.mp4", cuadros=60, fps=30.0)
    esperados = tiempos_alternados(60)
    escribir_csv(video, esperados)
    with abrir_fuente(archivo=video) as fuente:
        tiempos = [t for _, t in fuente]
        assert fuente.origen_tiempos == "csv"
    assert tiempos == pytest.approx(esperados, abs=1e-6)
    # El contenedor diría 59/30 s; el CSV dice otra cosa y es el que manda.
    assert tiempos[-1] != pytest.approx(59 / 30.0, abs=0.05)


def test_reporta_fps_real_y_jitter_medidos(tmp_path):
    video = escribir_video(tmp_path / "torre.mp4", cuadros=60, fps=30.0)
    escribir_csv(video, tiempos_alternados(60))
    with abrir_fuente(archivo=video) as fuente:
        assert fuente.fps_nominal == pytest.approx(30.0, abs=0.5)
        assert fuente.fps_real == pytest.approx(50.0, abs=0.6)
        assert fuente.jitter_ms == pytest.approx(5.0, abs=0.1)
        assert fuente.hueco_max_ms == pytest.approx(25.0, abs=0.1)


def test_error_claro_si_el_archivo_no_existe(tmp_path):
    falta = tmp_path / "no_esta.mp4"
    with pytest.raises(ErrorCaptura) as error:
        abrir_fuente(archivo=falta)
    mensaje = str(error.value)
    assert "no_esta.mp4" in mensaje
    assert "No existe" in mensaje
    assert "ruta" in mensaje  # dice qué hacer: revisar la ruta


def test_error_claro_si_fps_menor_a_25(tmp_path):
    video = escribir_video(tmp_path / "lento.mp4", cuadros=30, fps=10.0)
    with pytest.raises(ErrorCaptura) as error:
        abrir_fuente(archivo=video)
    mensaje = str(error.value)
    assert "25 cuadros por segundo" in mensaje
    assert "luz" in mensaje
    assert "resolución" in mensaje


# --- Pruebas adicionales ---------------------------------------------------------------


def test_error_claro_si_hay_huecos_mayores_de_100_ms(tmp_path):
    video = escribir_video(tmp_path / "torre.mp4", cuadros=60, fps=30.0)
    tiempos = [i / 30.0 for i in range(60)]
    tiempos = [t + (0.25 if i >= 30 else 0.0) for i, t in enumerate(tiempos)]
    escribir_csv(video, tiempos)
    with pytest.raises(ErrorCaptura) as error:
        abrir_fuente(archivo=video)
    assert "100 ms" in str(error.value)
    # Sin validar se puede abrir para inspeccionar, y el hueco queda reportado.
    with abrir_fuente(archivo=video, validar=False) as fuente:
        assert fuente.hueco_max_ms == pytest.approx(250.0 + 1000.0 / 30.0, abs=0.5)


def test_exige_exactamente_una_fuente(tmp_path):
    with pytest.raises(ValueError):
        abrir_fuente()
    with pytest.raises(ValueError):
        abrir_fuente(camara=0, archivo=tmp_path / "x.mp4")


def test_grabar_guarda_el_video_y_su_csv_de_tiempos(tmp_path):
    video = escribir_video(tmp_path / "origen.mp4", cuadros=60, fps=30.0)
    originales = tiempos_alternados(60)
    escribir_csv(video, originales)
    copia = tmp_path / "plan_b" / "medicion.mp4"
    with abrir_fuente(archivo=video) as fuente:
        fuente.grabar(copia)
        entregados = [t for _, t in fuente]
    assert copia.is_file()
    assert ruta_tiempos(copia).is_file()
    with abrir_fuente(archivo=copia) as regrabada:
        assert regrabada.origen_tiempos == "csv"
        tiempos = [t for _, t in regrabada]
    assert len(tiempos) == 60
    relativos = [t - entregados[0] for t in entregados]
    assert tiempos == pytest.approx(relativos, abs=1e-5)


class CapturaFalsa:
    """Imita cv2.VideoCapture sin tocar hardware."""

    def __init__(self, abre=True, cuadros=None, pos_msec=None, fps=30.0):
        self.abre = abre
        self.cuadros = cuadros
        self.pos_msec = pos_msec
        self.fps = fps
        self.leidos = 0
        self.liberada = False

    def isOpened(self):
        return self.abre and not self.liberada

    def _avanza(self):
        if self.liberada or (self.cuadros is not None and self.leidos >= self.cuadros):
            return False
        self.leidos += 1
        return True

    def grab(self):
        return self._avanza()

    def read(self):
        if not self._avanza():
            return False, None
        time.sleep(0.002)  # una cámara real bloquea hasta el siguiente cuadro
        return True, _cuadro(self.leidos)

    def get(self, propiedad):
        if propiedad == cv2.CAP_PROP_FPS:
            return self.fps
        if propiedad == cv2.CAP_PROP_POS_MSEC:
            return 0.0 if self.pos_msec is None else self.pos_msec(self.leidos)
        return 0.0

    def set(self, propiedad, valor):
        return True

    def release(self):
        self.liberada = True


def test_sin_tiempos_del_contenedor_usa_fps_nominal_y_lo_declara(tmp_path, monkeypatch):
    video = tmp_path / "sin_tiempos.mp4"
    video.write_bytes(b"contenido de relleno")
    monkeypatch.setattr(
        captura, "_nueva_captura", lambda *a: CapturaFalsa(cuadros=40, fps=30.0)
    )
    with abrir_fuente(archivo=video) as fuente:
        assert fuente.origen_tiempos == "nominal"
        assert fuente.tiempos_medidos is False
        assert "nominales" in fuente.aviso
        assert fuente.jitter_ms is None  # no medido, nunca 0
        tiempos = [t for _, t in fuente]
    assert len(tiempos) == 40
    assert tiempos == pytest.approx([i / 30.0 for i in range(40)])


class RelojFalso:
    """Avanza un paso fijo cada vez que se le pregunta la hora."""

    def __init__(self, paso_s):
        self.paso_s = paso_s
        self.t = 100.0

    def __call__(self):
        self.t += self.paso_s
        return self.t


def test_camara_entrega_tiempos_del_reloj_monotono(monkeypatch):
    usados = []

    def fabrica(indice, backend):
        usados.append((indice, backend))
        return CapturaFalsa()

    monkeypatch.setattr(captura, "_nueva_captura", fabrica)
    with abrir_fuente(camara=3, reloj=RelojFalso(1 / 60.0), calentamiento_s=0.5) as fuente:
        assert fuente.origen_tiempos == "reloj"
        assert fuente.fps_real == pytest.approx(60.0, rel=0.01)
        entregas = []
        for gris, t in fuente:
            entregas.append((gris, t))
            if len(entregas) == 30:
                break
        assert fuente.fps_real == pytest.approx(60.0, rel=0.01)
        assert fuente.jitter_ms == pytest.approx(0.0, abs=1e-3)
    assert usados[0] == (3, captura.backends_de_camara()[0][1])
    assert entregas[0][0].shape == (ALTO, ANCHO)
    tiempos = [t for _, t in entregas]
    assert tiempos[0] >= 0.0
    assert all(b - a == pytest.approx(1 / 60.0, abs=1e-6) for a, b in zip(tiempos, tiempos[1:]))


def test_error_claro_si_la_camara_no_abre(monkeypatch):
    monkeypatch.setattr(captura, "_nueva_captura", lambda *a: CapturaFalsa(abre=False))
    with pytest.raises(ErrorCaptura) as error:
        abrir_fuente(camara=0)
    mensaje = str(error.value)
    assert "No se pudo abrir la cámara 0" in mensaje
    assert "Cierra" in mensaje


def test_error_claro_si_la_camara_es_lenta(monkeypatch):
    monkeypatch.setattr(captura, "_nueva_captura", lambda *a: CapturaFalsa())
    with pytest.raises(ErrorCaptura) as error:
        abrir_fuente(camara=0, reloj=RelojFalso(1 / 15.0), calentamiento_s=0.5)
    mensaje = str(error.value)
    assert "25 cuadros por segundo" in mensaje
    assert "luz" in mensaje


def test_error_claro_si_la_camara_deja_un_hueco(monkeypatch):
    class RelojConHueco(RelojFalso):
        armado = False

        def __call__(self):
            self.t += 0.3 if self.armado else self.paso_s
            self.armado = False
            return self.t

    reloj = RelojConHueco(1 / 60.0)
    monkeypatch.setattr(captura, "_nueva_captura", lambda *a: CapturaFalsa())
    with abrir_fuente(camara=0, reloj=reloj, calentamiento_s=0.5) as fuente:
        with pytest.raises(ErrorCaptura) as error:
            for entregados, _ in enumerate(fuente):
                if entregados == 5:
                    reloj.armado = True
                assert entregados < 2000, "el hueco no se detectó"
    assert "100 ms" in str(error.value)


def test_elige_el_backend_por_sistema():
    assert captura.backends_de_camara("Darwin")[0] == ("AVFoundation", cv2.CAP_AVFOUNDATION)
    nombres_windows = [n for n, _ in captura.backends_de_camara("Windows")]
    assert nombres_windows[:2] == ["DirectShow", "MSMF"]
    assert captura.backends_de_camara("Linux")[0] == ("V4L2", cv2.CAP_V4L2)
    for sistema in ("Darwin", "Windows", "Linux", "Otro"):
        assert captura.backends_de_camara(sistema)[-1][1] == cv2.CAP_ANY


def test_no_importa_app_ni_otros_modulos_de_pulso():
    fuente = Path(captura.__file__).read_text(encoding="utf-8")
    for linea in fuente.splitlines():
        limpia = linea.strip()
        if limpia.startswith(("import ", "from ")):
            assert not limpia.startswith(("import app", "from app", "from pulso", "import pulso", "from ."))
