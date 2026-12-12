"""Fuente de cuadros: cámara o archivo, con marcas de tiempo reales.

Uso:

    with abrir_fuente(camara=0) as fuente:        # o abrir_fuente(archivo="medicion.mp4")
        for cuadro_gris, t_s in fuente:
            ...
        fuente.fps_real, fuente.jitter_ms          # medidos sobre los tiempos entregados

De dónde sale el tiempo de cada cuadro (`fuente.origen_tiempos`):

- `reloj`       cámara: reloj monótono leído en un hilo de captura dedicado, al recibir el cuadro.
- `csv`         archivo con un CSV de tiempos junto al video (`<nombre>.tiempos.csv`): ese manda.
- `contenedor`  archivo sin CSV: tiempo de presentación que trae el contenedor.
- `nominal`     el contenedor no trae tiempos: cuadro / cuadros por segundo nominales. En este caso
                `tiempos_medidos` es falso, `jitter_ms` es `None` (no medido) y `aviso` lo explica.

Este módulo no importa nada de `app/` ni de otros módulos de `pulso/`.
"""

from __future__ import annotations

import csv
import math
import platform
import queue
import threading
import time
from pathlib import Path

import cv2

FPS_MINIMO = 25.0
HUECO_MAXIMO_MS = 100.0
SUFIJO_TIEMPOS = ".tiempos.csv"

_CUADROS_DE_ARRANQUE = 5  # los primeros cuadros de una cámara llegan con retraso; no se miden
_FALLOS_SEGUIDOS_MAXIMOS = 30
_COLA_MAXIMA = 300


class ErrorCaptura(RuntimeError):
    """La fuente de cuadros no sirve para medir; el mensaje dice qué hacer."""


def ruta_tiempos(ruta_video) -> Path:
    """Ruta del CSV de tiempos que acompaña a un video: `torre.mp4` → `torre.tiempos.csv`."""
    ruta = Path(ruta_video)
    return ruta.with_name(ruta.stem + SUFIJO_TIEMPOS)


def backends_de_camara(sistema=None):
    """Backends de OpenCV a probar, en orden, según el sistema operativo: `[(nombre, id), ...]`."""
    sistema = sistema or platform.system()
    if sistema == "Darwin":
        propios = [("AVFoundation", cv2.CAP_AVFOUNDATION)]
    elif sistema == "Windows":
        propios = [("DirectShow", cv2.CAP_DSHOW), ("MSMF", cv2.CAP_MSMF)]
    elif sistema == "Linux":
        propios = [("V4L2", cv2.CAP_V4L2)]
    else:
        propios = []
    return propios + [("automático", cv2.CAP_ANY)]


def _nueva_captura(*argumentos):
    # Único punto que crea un cv2.VideoCapture; las pruebas lo sustituyen para no tocar hardware.
    return cv2.VideoCapture(*argumentos)


def _a_gris(cuadro):
    if cuadro.ndim == 2:
        return cuadro
    if cuadro.shape[2] == 4:
        return cv2.cvtColor(cuadro, cv2.COLOR_BGRA2GRAY)
    return cv2.cvtColor(cuadro, cv2.COLOR_BGR2GRAY)


class _Ritmo:
    """Estadística acumulada de los intervalos entre cuadros."""

    def __init__(self):
        self.cuadros = 0
        self._primero = 0.0
        self._ultimo = 0.0
        self._suma = 0.0
        self._suma_cuadrados = 0.0
        self._hueco_max = 0.0

    def agregar(self, t):
        """Registra un tiempo y devuelve el intervalo con el anterior (o `None` si es el primero)."""
        intervalo = None
        if self.cuadros == 0:
            self._primero = t
        else:
            intervalo = t - self._ultimo
            self._suma += intervalo
            self._suma_cuadrados += intervalo * intervalo
            self._hueco_max = max(self._hueco_max, intervalo)
        self._ultimo = t
        self.cuadros += 1
        return intervalo

    @property
    def fps(self):
        duracion = self._ultimo - self._primero
        if self.cuadros < 2 or duracion <= 0:
            return None
        return (self.cuadros - 1) / duracion

    @property
    def jitter_ms(self):
        n = self.cuadros - 1
        if n < 1:
            return None
        media = self._suma / n
        varianza = max(self._suma_cuadrados / n - media * media, 0.0)
        return 1000.0 * math.sqrt(varianza)

    @property
    def hueco_max_ms(self):
        if self.cuadros < 2:
            return None
        return 1000.0 * self._hueco_max


class _Fuente:
    """Base común: iterar entrega `(cuadro_gris, t_segundos)`; `grabar` guarda lo que se entrega."""

    origen = None  # "camara" o "archivo"
    origen_tiempos = None  # "reloj", "csv", "contenedor" o "nominal"
    tiempos_medidos = True
    aviso = ""
    fps_nominal = None
    backend = None

    def __init__(self):
        self._ritmo = _Ritmo()
        self._ritmo_previo = None
        self._grabacion = None

    # --- ritmo medido ---

    def _ritmo_vigente(self):
        if self._ritmo.cuadros >= 3 or self._ritmo_previo is None:
            return self._ritmo
        return self._ritmo_previo

    @property
    def fps_real(self):
        """Cuadros por segundo medidos sobre los tiempos de los cuadros (`None` si aún no hay dos)."""
        return self._ritmo_vigente().fps

    @property
    def jitter_ms(self):
        """Desviación estándar del intervalo entre cuadros, en ms. `None` si no se pudo medir."""
        if not self.tiempos_medidos:
            return None
        return self._ritmo_vigente().jitter_ms

    @property
    def hueco_max_ms(self):
        """Mayor intervalo entre dos cuadros seguidos, en ms."""
        return self._ritmo_vigente().hueco_max_ms

    # --- grabación para el plan B ---

    def grabar(self, ruta):
        """Guarda en `ruta` los cuadros que se entreguen desde ahora y, junto a él, su CSV de tiempos.

        La grabación termina con `detener_grabacion()` o al cerrar la fuente. El CSV lleva el tiempo
        real de cada cuadro (el primero grabado es 0) y es el que manda al volver a abrir el video.
        """
        self.detener_grabacion()
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self._grabacion = {"ruta": ruta, "escritor": None, "tiempos": []}
        return ruta

    def _grabar_cuadro(self, gris, t):
        grabacion = self._grabacion
        if grabacion is None:
            return
        if grabacion["escritor"] is None:
            alto, ancho = gris.shape[:2]
            fps = self.fps_real or self.fps_nominal or 30.0
            escritor = cv2.VideoWriter(
                str(grabacion["ruta"]), cv2.VideoWriter_fourcc(*"mp4v"), float(fps), (ancho, alto)
            )
            if not escritor.isOpened():
                self._grabacion = None
                raise ErrorCaptura(
                    f"No se pudo crear el video {grabacion['ruta']}. Usa una ruta con extensión .mp4 "
                    "en una carpeta donde se pueda escribir."
                )
            grabacion["escritor"] = escritor
        grabacion["escritor"].write(cv2.cvtColor(gris, cv2.COLOR_GRAY2BGR))
        grabacion["tiempos"].append(t)

    def detener_grabacion(self):
        """Cierra el video en curso y escribe su CSV de tiempos. Devuelve la ruta del video o `None`."""
        grabacion, self._grabacion = self._grabacion, None
        if grabacion is None:
            return None
        if grabacion["escritor"] is None:
            return None  # no llegó ningún cuadro: no se deja un video vacío
        grabacion["escritor"].release()
        tiempos = grabacion["tiempos"]
        with ruta_tiempos(grabacion["ruta"]).open("w", newline="", encoding="utf-8") as archivo:
            escritor_csv = csv.writer(archivo)
            escritor_csv.writerow(["cuadro", "t_s"])
            for i, t in enumerate(tiempos):
                escritor_csv.writerow([i, f"{t - tiempos[0]:.6f}"])
        return grabacion["ruta"]

    # --- ciclo de vida ---

    def cerrar(self):
        self.detener_grabacion()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrar()
        return False

    def __iter__(self):
        return self.cuadros()

    def cuadros(self):
        raise NotImplementedError


# --- Archivo ----------------------------------------------------------------------------


def _leer_csv_de_tiempos(ruta_csv):
    tiempos = []
    try:
        with ruta_csv.open(newline="", encoding="utf-8") as archivo:
            for fila in csv.reader(archivo):
                if not fila or not fila[-1].strip():
                    continue
                try:
                    tiempos.append(float(fila[-1]))
                except ValueError:
                    if tiempos:
                        raise
                    continue  # encabezado
    except (OSError, ValueError) as error:
        raise ErrorCaptura(
            f"No se pudo leer el CSV de tiempos {ruta_csv} ({error}). Debe tener una fila por cuadro "
            "con el tiempo en segundos en la última columna; corrígelo o bórralo para usar los "
            "tiempos del video."
        ) from error
    if any(b <= a for a, b in zip(tiempos, tiempos[1:])):
        raise ErrorCaptura(
            f"El CSV de tiempos {ruta_csv} no es creciente. Vuelve a grabar la medición o borra el "
            "CSV para usar los tiempos del video."
        )
    return tiempos


class _FuenteArchivo(_Fuente):
    origen = "archivo"

    def __init__(self, archivo, validar=True):
        super().__init__()
        self.ruta = Path(archivo)
        if not self.ruta.is_file():
            raise ErrorCaptura(
                f"No existe el archivo de video {self.ruta}. Revisa la ruta y vuelve a intentar."
            )
        self._captura = None
        self._consumida = False
        captura = self._abrir()
        nominal = captura.get(cv2.CAP_PROP_FPS)
        self.fps_nominal = float(nominal) if nominal and math.isfinite(nominal) and nominal > 0 else None

        ruta_csv = ruta_tiempos(self.ruta)
        if ruta_csv.is_file():
            self.tiempos = _leer_csv_de_tiempos(ruta_csv)
            self.origen_tiempos = "csv"
            self._captura = captura
        else:
            self.tiempos = self._tiempos_del_contenedor(captura)
            captura.release()
            self._captura = self._abrir()

        for t in self.tiempos:
            self._ritmo.agregar(t)
        if len(self.tiempos) < 2:
            self.cerrar()
            raise ErrorCaptura(
                f"El video {self.ruta} tiene menos de dos cuadros con tiempo. Graba de nuevo la medición."
            )
        if validar:
            try:
                self.comprobar()
            except ErrorCaptura:
                self.cerrar()
                raise

    def _abrir(self):
        captura = _nueva_captura(str(self.ruta))
        if not captura.isOpened():
            captura.release()
            raise ErrorCaptura(
                f"No se pudo leer el video {self.ruta}. Comprueba que sea un video completo "
                "(.mp4, .mov o .avi) y que ninguna otra aplicación lo tenga abierto."
            )
        return captura

    def _tiempos_del_contenedor(self, captura):
        tiempos = []
        while captura.grab():
            tiempos.append(captura.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
        crecientes = len(tiempos) >= 2 and all(b > a for a, b in zip(tiempos, tiempos[1:]))
        if crecientes:
            self.origen_tiempos = "contenedor"
            return tiempos
        if self.fps_nominal is None:
            raise ErrorCaptura(
                f"El video {self.ruta} no trae tiempos de presentación ni cuadros por segundo. "
                "Grábalo de nuevo con el nodo, que guarda un CSV de tiempos junto al video."
            )
        self.origen_tiempos = "nominal"
        self.tiempos_medidos = False
        self.aviso = (
            "El video no trae tiempos de presentación: se usaron los cuadros por segundo nominales "
            f"({self.fps_nominal:.2f}). fps_real repite ese valor nominal y jitter_ms no está medido."
        )
        return [i / self.fps_nominal for i in range(len(tiempos))]

    def comprobar(self):
        """Lanza `ErrorCaptura` si el video no alcanza 25 cuadros por segundo o tiene huecos > 100 ms."""
        fps = self._ritmo.fps
        if fps is None or fps < FPS_MINIMO:
            valor = "sin dato" if fps is None else f"{fps:.1f}"
            raise ErrorCaptura(
                f"El video {self.ruta.name} va a {valor} cuadros por segundo reales y se necesitan al "
                f"menos {FPS_MINIMO:.0f} cuadros por segundo. Grábalo otra vez con más luz (con poca "
                "luz la cámara alarga la exposición), con menor resolución y sin otra aplicación "
                "usando la cámara."
            )
        hueco = self._ritmo.hueco_max_ms
        if hueco > HUECO_MAXIMO_MS:
            raise ErrorCaptura(
                f"El video {self.ruta.name} tiene un hueco de {hueco:.0f} ms entre cuadros y el máximo "
                f"es {HUECO_MAXIMO_MS:.0f} ms. Grábalo otra vez con menor resolución y cerrando los "
                "programas que carguen la computadora."
            )

    def cuadros(self):
        if self._consumida:  # segunda pasada: se vuelve a abrir desde el principio
            if self._captura is not None:
                self._captura.release()
            self._captura = self._abrir()
        self._consumida = True
        captura = self._captura
        for t in self.tiempos:
            if self._captura is not captura:
                return  # la fuente se cerró
            ok, cuadro = captura.read()
            if not ok or cuadro is None:
                return
            gris = _a_gris(cuadro)
            self._grabar_cuadro(gris, t)
            yield gris, float(t)

    def cerrar(self):
        super().cerrar()
        if self._captura is not None:
            self._captura.release()
            self._captura = None


# --- Cámara -----------------------------------------------------------------------------

_QUE_HACER_CAMARA_LENTA = (
    "Pon más luz (con poca luz la cámara alarga la exposición), baja la resolución y cierra otras "
    "aplicaciones que usen la cámara."
)


class _FuenteCamara(_Fuente):
    origen = "camara"
    origen_tiempos = "reloj"

    def __init__(
        self,
        camara,
        ancho=None,
        alto=None,
        fps=None,
        validar=True,
        reloj=time.perf_counter,
        calentamiento_s=1.0,
        espera_s=5.0,
    ):
        super().__init__()
        self.indice = int(camara)
        self._validar = validar
        self._reloj = reloj
        self._espera_s = espera_s
        self._captura = None
        for nombre, identificador in backends_de_camara():
            candidata = _nueva_captura(self.indice, identificador)
            if candidata.isOpened():
                self._captura, self.backend = candidata, nombre
                break
            candidata.release()
        if self._captura is None:
            raise ErrorCaptura(
                f"No se pudo abrir la cámara {self.indice}. Cierra otras aplicaciones que la usen "
                "(videollamadas, la app de Cámara), revisa que esté conectada y que el sistema le dé "
                "permiso de cámara a este programa, o usa un video con --archivo."
            )
        if ancho:
            self._captura.set(cv2.CAP_PROP_FRAME_WIDTH, float(ancho))
        if alto:
            self._captura.set(cv2.CAP_PROP_FRAME_HEIGHT, float(alto))
        if fps:
            self._captura.set(cv2.CAP_PROP_FPS, float(fps))
        nominal = self._captura.get(cv2.CAP_PROP_FPS)
        self.fps_nominal = float(nominal) if nominal and math.isfinite(nominal) and nominal > 0 else None

        self.cuadros_descartados = 0
        self._cola = queue.Queue(maxsize=_COLA_MAXIMA)
        self._alto = threading.Event()
        self._t0 = None
        self._ultimo = None
        self._hilo = threading.Thread(target=self._capturar, name="pulso-captura", daemon=True)
        self._hilo.start()
        try:
            self._calentar(calentamiento_s)
        except ErrorCaptura:
            self.cerrar()
            raise

    def _capturar(self):
        """Hilo dedicado: lee cuadros y les pone la hora del reloj monótono en cuanto llegan."""
        fallos = 0
        while not self._alto.is_set():
            ok, cuadro = self._captura.read()
            t = self._reloj()
            if not ok or cuadro is None:
                fallos += 1
                if fallos >= _FALLOS_SEGUIDOS_MAXIMOS:
                    self._cola_poner(None)
                    return
                time.sleep(0.01)
                continue
            fallos = 0
            if self._t0 is None:
                self._t0 = t
            entrega = (_a_gris(cuadro), t - self._t0)
            self._ultimo = entrega
            self._cola_poner(entrega)

    def _cola_poner(self, entrega):
        try:
            self._cola.put_nowait(entrega)
        except queue.Full:
            self.cuadros_descartados += 1

    def _siguiente(self):
        while True:
            try:
                entrega = self._cola.get(timeout=0.1 if self._alto.is_set() else self._espera_s)
            except queue.Empty:
                entrega = None
                if self._alto.is_set():
                    return None
            if entrega is None:
                if self._alto.is_set():
                    return None
                raise ErrorCaptura(
                    f"La cámara {self.indice} dejó de entregar cuadros. Revisa el cable, cierra otras "
                    "aplicaciones que la usen y vuelve a tomar el pulso."
                )
            return entrega

    def _calentar(self, calentamiento_s):
        for _ in range(_CUADROS_DE_ARRANQUE):
            self._siguiente()
        ritmo = _Ritmo()
        _, inicio = self._siguiente()
        ritmo.agregar(inicio)
        while True:
            _, t = self._siguiente()
            ritmo.agregar(t)
            if t - inicio >= calentamiento_s:
                break
        self._ritmo_previo = ritmo
        if self._validar and (ritmo.fps is None or ritmo.fps < FPS_MINIMO):
            medido = "sin dato" if ritmo.fps is None else f"{ritmo.fps:.1f}"
            raise ErrorCaptura(
                f"La cámara {self.indice} entrega {medido} cuadros por segundo y se necesitan "
                f"al menos {FPS_MINIMO:.0f} cuadros por segundo. {_QUE_HACER_CAMARA_LENTA}"
            )

    def ultimo_cuadro(self):
        """El cuadro más reciente `(cuadro_gris, t_segundos)` sin consumirlo (para marcar zonas)."""
        return self._ultimo

    def cuadros(self):
        """Entrega cuadros desde ahora (descarta los que quedaron en espera) hasta `cerrar()`."""
        while True:
            try:
                self._cola.get_nowait()
            except queue.Empty:
                break
        self._ritmo = _Ritmo()
        while True:
            entrega = self._siguiente()
            if entrega is None:
                return
            gris, t = entrega
            intervalo = self._ritmo.agregar(t)
            if self._validar and intervalo is not None and 1000.0 * intervalo > HUECO_MAXIMO_MS:
                raise ErrorCaptura(
                    f"La cámara {self.indice} dejó un hueco de {1000.0 * intervalo:.0f} ms entre cuadros "
                    f"y el máximo es {HUECO_MAXIMO_MS:.0f} ms. {_QUE_HACER_CAMARA_LENTA}"
                )
            self._grabar_cuadro(gris, t)
            yield gris, float(t)

    def cerrar(self):
        super().cerrar()
        self._alto.set()
        hilo = getattr(self, "_hilo", None)
        if hilo is not None and hilo.is_alive() and hilo is not threading.current_thread():
            hilo.join(timeout=2.0)
        if self._captura is not None:
            self._captura.release()
            self._captura = None


def abrir_fuente(camara=None, archivo=None, **opciones):
    """Abre una cámara (`camara=N`) o un video (`archivo=RUTA`).

    El objeto devuelto se itera y entrega `(cuadro_gris, t_segundos)`: el cuadro en gris (uint8) y su
    tiempo real en segundos. Expone `fps_real`, `jitter_ms` y `hueco_max_ms` medidos, `fps_nominal`,
    `origen_tiempos`, `tiempos_medidos`, `aviso`, `grabar(ruta)` y `cerrar()`; sirve con `with`.

    Opciones: `validar=False` no lanza error por menos de 25 cuadros por segundo ni por huecos de más
    de 100 ms (quien llama decide con los valores medidos). Solo cámara: `ancho`, `alto`, `fps`
    (lo que se le pide a la cámara), `calentamiento_s`, `espera_s` y `reloj`.

    Lanza `ErrorCaptura`, con un mensaje en español que dice qué hacer, si la fuente no abre, entrega
    menos de 25 cuadros por segundo o deja huecos mayores de 100 ms.
    """
    if (camara is None) == (archivo is None):
        raise ValueError("Indica exactamente una fuente: camara=N o archivo=RUTA.")
    if archivo is not None:
        return _FuenteArchivo(archivo, **opciones)
    return _FuenteCamara(camara, **opciones)
