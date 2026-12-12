"""Nodo local: el servidor mide con su propia cámara (o un video grabado) en un hilo.

La fuente de cuadros se inyecta con un *proveedor* (cámara, archivo o video sintético): las
pruebas usan el sintético y ninguna necesita cámara. `FUENTE_ARCHIVO` en el entorno hace que el
nodo use un video grabado (plan B) y la Medicion lo declara con `origen: archivo`.

Solo hay un nodo por servidor y una medición a la vez. Durante la medición se publica
`nodo_progreso` en el bus; al terminar la Medicion se guarda por el almacén y se publican
`medicion` y `estado`, igual que con `POST /api/mediciones`.
"""

from __future__ import annotations

import json
import os
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from pydantic import ValidationError

from app.config import obtener_config
from app.schemas import MedicionEntrada
from app.services import almacen, bus
from pulso import config as config_pulso
from pulso.captura import ErrorCaptura, abrir_fuente
from pulso.medir import medir
from pulso.sintetico import generar, parametros_caso
from pulso.zonas import validar

# Brillo medio (0 a 255) bajo el cual el cuadro es demasiado oscuro para seguir puntos.
BRILLO_MINIMO = 40.0
# Cada cuánto se vuelve a abrir la cámara para el estado (abrirla en cada petición es caro).
VIGENCIA_ESTADO_S = 5.0


class NodoOcupado(RuntimeError):
    """Ya hay una medición en curso, o aún no hay zonas."""


def _ahora() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _fps(tiempos) -> float | None:
    tiempos = np.asarray(tiempos, float)
    if tiempos.size < 2 or tiempos[-1] <= tiempos[0]:
        return None
    return round(float((tiempos.size - 1) / (tiempos[-1] - tiempos[0])), 2)


# --- Proveedores de cuadros ---


class ProveedorSintetico:
    """Video sintético de `pulso.sintetico` (caso «sano», «amarillo» o «rojo»); siempre demo."""

    origen = "sintetico"
    fuente = "archivo"  # para el estado: no es la cámara

    def __init__(self, caso: str = "sano"):
        self.caso = caso
        self._video = None

    def video(self):
        if self._video is None:
            self._video = generar(parametros_caso(self.caso, modo_camara="aleatorio"))
        return self._video

    def abrir(self):
        return self.video()

    def cuadro(self):
        video = self.video()
        return video.cuadros[0], _fps(video.tiempos_s)

    def tomada_en(self) -> str:
        return _ahora()

    def grabada_en(self) -> str | None:
        return None


class ProveedorArchivo:
    """Un video grabado (plan B), con su CSV de tiempos si lo tiene."""

    origen = "archivo"
    fuente = "archivo"

    def __init__(self, ruta):
        self.ruta = Path(ruta)

    def abrir(self):
        return abrir_fuente(archivo=self.ruta)

    def cuadro(self):
        with abrir_fuente(archivo=self.ruta, validar=False) as fuente:
            for gris, _ in fuente:
                return gris, fuente.fps_real
        return None, None

    def tomada_en(self) -> str:
        return self.grabada_en() or _ahora()

    def grabada_en(self) -> str | None:
        try:
            return datetime.fromtimestamp(self.ruta.stat().st_mtime, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        except OSError:
            return None


class ProveedorCamara:
    """La cámara de esta máquina (índice de OpenCV)."""

    origen = "camara"
    fuente = "camara"

    def __init__(self, indice: int = 0):
        self.indice = indice

    def abrir(self):
        return abrir_fuente(camara=self.indice)

    def cuadro(self):
        with abrir_fuente(camara=self.indice, validar=False) as fuente:
            for gris, _ in fuente:
                return gris, fuente.fps_real
        return None, None

    def tomada_en(self) -> str:
        return _ahora()

    def grabada_en(self) -> str | None:
        return None


def proveedor_por_defecto():
    """`FUENTE_ARCHIVO` (un video grabado) si está en el entorno; si no, la cámara 0."""
    archivo = os.environ.get("FUENTE_ARCHIVO", "").strip()
    return ProveedorArchivo(archivo) if archivo else ProveedorCamara(0)


# --- El nodo ---


class _Nodo:
    def __init__(self, proveedor=None):
        self.proveedor = proveedor
        self.candado = threading.Lock()
        self.hilo: threading.Thread | None = None
        self.edificio_id: str | None = None
        self.zonas: dict | None = None
        self.ultimo_error: str | None = None
        self.fps_medido: float | None = None
        self._estado_camara: tuple[float, dict] | None = None

    def obtener_proveedor(self):
        if self.proveedor is None:
            self.proveedor = proveedor_por_defecto()
        return self.proveedor


_nodo = _Nodo()


def reiniciar(proveedor=None) -> None:
    """Empieza de cero con otra fuente (las pruebas inyectan `ProveedorSintetico`)."""
    global _nodo
    _nodo = _Nodo(proveedor)


def esperar(segundos: float) -> bool:
    """Espera a que termine la medición en curso. True si no queda ninguna."""
    hilo = _nodo.hilo
    if hilo is not None:
        hilo.join(timeout=segundos)
        return not hilo.is_alive()
    return True


def midiendo() -> bool:
    return _nodo.hilo is not None and _nodo.hilo.is_alive()


def _ruta_zonas() -> Path:
    return obtener_config().ruta_bd_absoluta.parent / "zonas_nodo.json"


def zonas_guardadas() -> dict | None:
    if _nodo.zonas is None:
        ruta = _ruta_zonas()
        if ruta.exists():
            try:
                _nodo.zonas = json.loads(ruta.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
    return _nodo.zonas


def _cuadro_actual():
    """(cuadro gris o None, fps o None, mensaje de error o None), con unos segundos de vigencia."""
    ahora = time.monotonic()
    guardado = _nodo._estado_camara
    if guardado is not None and ahora - guardado[0] < VIGENCIA_ESTADO_S:
        return guardado[1]["cuadro"], guardado[1]["fps"], guardado[1]["error"]
    cuadro = fps = error = None
    try:
        cuadro, fps = _nodo.obtener_proveedor().cuadro()
    except (ErrorCaptura, OSError, ValueError) as e:
        error = str(e)
    _nodo._estado_camara = (ahora, {"cuadro": cuadro, "fps": fps, "error": error})
    return cuadro, fps, error


def cuadro_jpeg() -> bytes | None:
    """Un cuadro actual en JPEG (no se guarda), o None si no hay cámara."""
    import cv2

    if midiendo():
        return None
    cuadro, _, _ = _cuadro_actual()
    if cuadro is None:
        return None
    ok, datos = cv2.imencode(".jpg", np.asarray(cuadro))
    return datos.tobytes() if ok else None


def estado() -> dict:
    """El cuerpo de `GET /api/nodo/estado`."""
    proveedor = _nodo.obtener_proveedor()
    avisos: list[str] = []
    en_curso = midiendo()
    cuadro = fps = None
    if not en_curso:
        cuadro, fps, error = _cuadro_actual()
        if error:
            avisos.append(error)
    fps = _nodo.fps_medido or fps
    alto, ancho = (int(cuadro.shape[0]), int(cuadro.shape[1])) if cuadro is not None else (None, None)
    luz = None
    if cuadro is not None:
        luz = bool(float(np.mean(cuadro)) >= BRILLO_MINIMO)
        if not luz:
            avisos.append("Hay poca luz: encienda una lámpara y fije la exposición de la cámara.")
    fps_suficiente = None if fps is None else bool(fps >= config_pulso.FPS_MINIMO)
    if fps_suficiente is False:
        avisos.append(
            f"La cámara entrega {fps:.1f} cuadros por segundo y se necesitan {config_pulso.FPS_MINIMO:g}: "
            "use más luz con exposición fija."
        )
    zonas = zonas_guardadas()
    if zonas is None:
        avisos.append("Marque las zonas de los pisos y tres referencias antes de medir.")
    return {
        "camara_disponible": en_curso or cuadro is not None,
        "fuente": proveedor.fuente,
        "grabada_en": proveedor.grabada_en() if proveedor.fuente == "archivo" else None,
        "ancho_px": ancho,
        "alto_px": alto,
        "fps_real": fps,
        "fps_suficiente": fps_suficiente,
        "luz_suficiente": luz,
        "zonas": zonas,
        "midiendo": en_curso,
        "edificio_id": _nodo.edificio_id if en_curso else None,
        "avisos": avisos,
        "ultimo_error": _nodo.ultimo_error,
    }


def guardar_zonas(zonas: dict) -> dict:
    """Valida las zonas contra el tamaño del cuadro (si se conoce) y las guarda.

    Lanza `ValueError` en español si no caben en el cuadro.
    """
    cuadro, _, _ = (None, None, None) if midiendo() else _cuadro_actual()
    if cuadro is not None:
        validar(zonas, int(cuadro.shape[1]), int(cuadro.shape[0]))
    ruta = _ruta_zonas()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(zonas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _nodo.zonas = zonas
    return zonas


def _linea_base_hz(edificio: dict) -> float | None:
    linea_base_id = edificio.get("linea_base_id")
    medicion = almacen.obtener_medicion(linea_base_id) if linea_base_id else None
    return float(medicion["f0_hz"]) if medicion and medicion.get("f0_hz") else None


def iniciar(edificio: dict, duracion_s: float, como_linea_base: bool) -> str:
    """Arranca la medición en un hilo y devuelve la hora de inicio. Lanza `NodoOcupado`."""
    with _nodo.candado:
        if midiendo():
            raise NodoOcupado("Ya hay una medición en curso; espere a que termine.")
        zonas = zonas_guardadas()
        if zonas is None:
            raise NodoOcupado("Aún no hay zonas: márquelas antes de medir.")
        f_base = None if como_linea_base else _linea_base_hz(edificio)
        iniciada_en = _ahora()
        _nodo.edificio_id = edificio["id"]
        _nodo.ultimo_error = None
        _nodo.hilo = threading.Thread(
            target=_medir,
            args=(_nodo, edificio["id"], zonas, float(duracion_s), f_base, como_linea_base),
            name="nodo-local",
            daemon=True,
        )
        _nodo.hilo.start()
    return iniciada_en


def _medir(nodo: _Nodo, edificio_id, zonas, duracion_s, f_base, como_linea_base) -> None:
    proveedor = nodo.obtener_proveedor()
    try:
        tomada_en = proveedor.tomada_en()
        resultado = medir(
            proveedor.abrir(),
            zonas,
            duracion_s=duracion_s,
            f_base_hz=f_base,
            al_progreso=lambda avance: bus.publicar("nodo_progreso", avance),
        )
        if resultado.get("fps_real"):
            nodo.fps_medido = resultado["fps_real"]
        if not resultado.get("fps_real") or not resultado.get("duracion_s"):
            # El contrato exige fps_real y duracion_s mayores que 0: esto no es una Medicion.
            nodo.ultimo_error = resultado.get("motivo_rechazo") or "la medición no produjo datos"
            return
        cuerpo = MedicionEntrada.model_validate(
            {
                "edificio_id": edificio_id,
                "tomada_en": tomada_en,
                "origen": proveedor.origen,
                "demo_data": proveedor.origen == "sintetico",
                **resultado,
            }
        ).model_dump(mode="json")
        medicion = almacen.guardar_medicion(cuerpo)
        if como_linea_base and medicion["aceptada"]:
            almacen.fijar_linea_base(edificio_id, medicion["id"])
        bus.publicar("medicion", medicion)
        bus.publicar("estado", almacen.edificio_con_estado(edificio_id)["estado"])
    except (ErrorCaptura, ValueError, ValidationError, OSError) as error:
        nodo.ultimo_error = str(error)
