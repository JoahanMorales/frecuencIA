"""Grabador del nodo de la Jetson: marcas de tiempo reales por cuadro, en el formato de pulso."""

import csv
import time

import numpy as np

from jetson import grabar
from pulso.captura import abrir_fuente, ruta_tiempos


class CamaraFalsa:
    """Entrega cuadros con textura; `intervalos` dice cuánto avanza el reloj falso en cada lectura."""

    def __init__(self, intervalos, alto=120, ancho=160):
        self.intervalos = list(intervalos)
        self.t = 100.0
        self.leidos = 0
        self.tiempos_de_lectura = []
        self._base = (np.random.default_rng(7).random((alto, ancho)) * 255).astype(np.uint8)

    def reloj(self):
        return self.t

    def read(self):
        if self.leidos >= len(self.intervalos):
            return False, None
        self.t += self.intervalos[self.leidos]
        self.tiempos_de_lectura.append(self.t)
        self.leidos += 1
        return True, np.roll(self._base, self.leidos % 5, axis=1)

    def release(self):
        pass


def _grabar(tmp_path, intervalos, duracion_s=2.0):
    camara = CamaraFalsa(intervalos)
    informe = grabar.grabar(camara, tmp_path, "torre", duracion_s=duracion_s, reloj=camara.reloj, descarte=5)
    return camara, informe


def test_las_marcas_de_tiempo_salen_del_reloj_monotonico(tmp_path):
    assert grabar.RELOJ is time.monotonic
    camara, informe = _grabar(tmp_path, [1 / 30] * 200)
    assert informe["aceptada"], informe["motivo"]
    with ruta_tiempos(informe["video"]).open(newline="", encoding="utf-8") as archivo:
        filas = list(csv.reader(archivo))
    assert filas[0] == ["cuadro", "t_s"]
    tiempos = [float(fila[1]) for fila in filas[1:]]
    assert len(tiempos) == informe["cuadros"]
    # Cada marca es la hora del reloj en el momento de leer ese cuadro (los 5 primeros se descartan).
    esperados = [t - camara.tiempos_de_lectura[5] for t in camara.tiempos_de_lectura[5 : 5 + len(tiempos)]]
    assert np.allclose(tiempos, esperados, atol=1e-6)
    assert tiempos[0] == 0.0 and 2.0 <= tiempos[-1] < 2.0 + 2 / 30


def test_un_hueco_de_mas_de_100_ms_se_reporta_y_no_se_mide(tmp_path):
    intervalos = [1 / 30] * 40 + [0.180] + [1 / 30] * 200
    _, informe = _grabar(tmp_path, intervalos)
    assert informe["aceptada"] is False
    assert "180 ms" in informe["motivo"] and "100 ms" in informe["motivo"]
    assert round(informe["hueco_max_ms"]) == 180
    assert informe["video"] is None
    assert not (tmp_path / "torre.mp4").exists() and not (tmp_path / "torre.tiempos.csv").exists()


def test_menos_de_25_cuadros_por_segundo_se_rechaza_con_el_numero(tmp_path):
    _, informe = _grabar(tmp_path, [1 / 20] * 200)
    assert informe["aceptada"] is False
    assert "20.0 cuadros por segundo" in informe["motivo"] and "25" in informe["motivo"]
    assert abs(informe["fps_real"] - 20.0) < 0.01
    assert informe["video"] is None and not (tmp_path / "torre.mp4").exists()


def test_la_camara_que_se_corta_se_reporta_sin_inventar(tmp_path):
    _, informe = _grabar(tmp_path, [1 / 30] * 20)
    assert informe["aceptada"] is False
    assert "dejó de entregar cuadros" in informe["motivo"]
    assert informe["video"] is None


def test_la_foto_de_referencia_se_toma_antes_de_grabar(tmp_path):
    _, informe = _grabar(tmp_path, [1 / 30] * 200)
    assert informe["referencia"] == tmp_path / "torre.referencia.png"
    assert informe["referencia"].stat().st_size > 0
    assert informe["resolucion"] == [160, 120]


def test_el_archivo_de_tiempos_lo_lee_pulso_captura(tmp_path):
    intervalos = [1 / 30 + (0.002 if i % 2 else -0.002) for i in range(200)]
    _, informe = _grabar(tmp_path, intervalos)
    assert informe["aceptada"], informe["motivo"]
    with abrir_fuente(archivo=informe["video"]) as fuente:
        assert fuente.origen_tiempos == "csv"
        entregados = [t for _, t in fuente]
        assert len(entregados) == informe["cuadros"]
        assert abs(fuente.fps_real - informe["fps_real"]) < 0.01
        assert abs(fuente.jitter_ms - informe["jitter_ms"]) < 0.01
        assert abs(fuente.jitter_ms - 2.0) < 0.1
