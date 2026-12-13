"""Grabador del nodo de campo en la Jetson: video de la ventana de medición con la hora real de cada cuadro.

    python3 jetson/grabar.py --csi            cámara de cable plano (IMX219) por GStreamer
    python3 jetson/grabar.py --usb 0          cámara USB por V4L2
    python3 jetson/grabar.py --pipeline "..." otra tubería de GStreamer que termine en appsink

Deja en la carpeta de salida (por defecto `jetson/capturas/`, ignorada por git):
    <nombre>.referencia.png   foto de la escena quieta, tomada antes de grabar; no sale de esta máquina
    <nombre>.mp4              la ventana de medición
    <nombre>.tiempos.csv      `cuadro,t_s`: la hora de cada cuadro, el primero en 0 (formato de pulso)

Este archivo no mide: la medición la hace `pulso` con `python -m pulso.nodo --archivo <nombre>.mp4`.
Solo usa NumPy y OpenCV para poder correr con el OpenCV de JetPack, que es el que trae GStreamer.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import queue
import sys
import threading
import time
from pathlib import Path

import cv2

# La hora de cada cuadro sale de aquí, en el hilo de captura, en cuanto el cuadro llega.
RELOJ = time.monotonic
FPS_MINIMO = 25.0
HUECO_MAXIMO_MS = 100.0
CARPETA = Path(__file__).resolve().parent / "capturas"
_FALLOS_SEGUIDOS_MAXIMOS = 30
_COLA_MAXIMA = 600


def tuberia_csi(sensor=0, ancho=1280, alto=720, fps=60):
    """Tubería de GStreamer para una cámara de cable plano de la Jetson; entrega cuadros en gris."""
    return (
        f"nvarguscamerasrc sensor-id={sensor} ! "
        f"video/x-raw(memory:NVMM),width={ancho},height={alto},framerate={fps}/1 ! "
        "nvvidconv ! video/x-raw,format=GRAY8 ! appsink drop=false max-buffers=8 sync=false"
    )


def _a_gris(cuadro):
    if cuadro.ndim == 2:
        return cuadro
    if cuadro.shape[2] == 1:
        return cuadro[:, :, 0]
    return cv2.cvtColor(cuadro, cv2.COLOR_BGR2GRAY)


def _capturar(captura, cola, duracion_s, reloj, descarte):
    """Hilo de captura: lee, pone la hora y encola. Termina con `None` (cámara cortada) o `"fin"`."""
    leidos, fallos, t0 = 0, 0, None
    while True:
        ok, cuadro = captura.read()
        t = reloj()
        if not ok or cuadro is None:
            fallos += 1
            if fallos >= _FALLOS_SEGUIDOS_MAXIMOS:
                cola.put(None)
                return
            time.sleep(0.01)
            continue
        fallos = 0
        leidos += 1
        if leidos < descarte:
            continue  # los primeros cuadros de una cámara llegan con retraso
        if leidos == descarte:
            cola.put(("referencia", _a_gris(cuadro), t))
            continue
        if t0 is None:
            t0 = t
        cola.put(("cuadro", _a_gris(cuadro), t - t0))
        if t - t0 >= duracion_s:
            cola.put("fin")
            return


def _ritmo(tiempos):
    """(cuadros por segundo reales, jitter en ms, hueco mayor en ms) de una lista de tiempos."""
    if len(tiempos) < 2 or tiempos[-1] <= tiempos[0]:
        return None, None, None
    intervalos = [b - a for a, b in itertools.pairwise(tiempos)]
    media = sum(intervalos) / len(intervalos)
    varianza = max(sum(i * i for i in intervalos) / len(intervalos) - media * media, 0.0)
    fps = (len(tiempos) - 1) / (tiempos[-1] - tiempos[0])
    return fps, 1000.0 * math.sqrt(varianza), 1000.0 * max(intervalos)


def _motivo(completa, fps, hueco_ms):
    if not completa:
        return "La cámara dejó de entregar cuadros antes de terminar la ventana: revise el cable y vuelva a grabar."
    if fps is None or fps < FPS_MINIMO:
        valor = "sin dato de" if fps is None else f"{fps:.1f}"
        return (
            f"La cámara entregó {valor} cuadros por segundo reales y se necesitan al menos {FPS_MINIMO:.0f}: "
            "ponga más luz o baje la resolución."
        )
    if hueco_ms > HUECO_MAXIMO_MS:
        return (
            f"Hubo un hueco de {hueco_ms:.0f} ms entre cuadros y el máximo es {HUECO_MAXIMO_MS:.0f} ms: "
            "cierre lo que cargue la Jetson y vuelva a grabar."
        )
    return None


def grabar(captura, carpeta, nombre, duracion_s=20.0, reloj=RELOJ, descarte=5, fps_nominal=30.0):
    """Graba `duracion_s` segundos de `captura` (algo con `read()`). Devuelve el informe de la grabación.

    Si la grabación no sirve para medir (cámara cortada, menos de 25 cuadros por segundo reales o un
    hueco de más de 100 ms) el video y sus tiempos se borran y el informe lleva el motivo con el
    número medido: `aceptada` es falso y `video` es `None`.
    """
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    video, ruta_csv = carpeta / f"{nombre}.mp4", carpeta / f"{nombre}.tiempos.csv"
    referencia = None
    cola = queue.Queue(maxsize=_COLA_MAXIMA)
    hilo = threading.Thread(
        target=_capturar, args=(captura, cola, duracion_s, reloj, max(int(descarte), 1)), name="jetson-captura", daemon=True
    )
    hilo.start()
    escritor, tiempos, resolucion, completa = None, [], None, False
    while True:
        entrega = cola.get()
        if entrega is None or entrega == "fin":
            completa = entrega == "fin"
            break
        tipo, gris, t = entrega
        if tipo == "referencia":
            referencia = carpeta / f"{nombre}.referencia.png"
            cv2.imwrite(str(referencia), gris)
            continue
        if escritor is None:
            alto, ancho = gris.shape[:2]
            resolucion = [ancho, alto]
            escritor = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), float(fps_nominal), (ancho, alto))
            if not escritor.isOpened():
                raise OSError(f"No se pudo crear el video {video}.")
        escritor.write(cv2.cvtColor(gris, cv2.COLOR_GRAY2BGR))
        tiempos.append(t)
    hilo.join(timeout=2.0)
    if escritor is not None:
        escritor.release()

    fps, jitter_ms, hueco_ms = _ritmo(tiempos)
    motivo = _motivo(completa, fps, hueco_ms)
    if motivo is None:
        with ruta_csv.open("w", newline="", encoding="utf-8") as archivo:
            escritor_csv = csv.writer(archivo)
            escritor_csv.writerow(["cuadro", "t_s"])
            for i, t in enumerate(tiempos):
                escritor_csv.writerow([i, f"{t:.6f}"])
    else:
        video.unlink(missing_ok=True)
        ruta_csv.unlink(missing_ok=True)
    return {
        "aceptada": motivo is None,
        "motivo": motivo,
        "cuadros": len(tiempos),
        "duracion_s": tiempos[-1] if tiempos else 0.0,
        "fps_real": fps,
        "jitter_ms": jitter_ms,
        "hueco_max_ms": hueco_ms,
        "resolucion": resolucion,
        "referencia": referencia,
        "video": video if motivo is None else None,
        "tiempos": ruta_csv if motivo is None else None,
    }


def _abrir(args):
    if args.usb is not None:
        captura = cv2.VideoCapture(args.usb, cv2.CAP_V4L2)
        captura.set(cv2.CAP_PROP_FRAME_WIDTH, float(args.ancho))
        captura.set(cv2.CAP_PROP_FRAME_HEIGHT, float(args.alto))
        captura.set(cv2.CAP_PROP_FPS, float(args.fps))
        return captura, f"USB {args.usb} (V4L2)"
    tuberia = args.pipeline or tuberia_csi(args.sensor, args.ancho, args.alto, args.fps)
    if "GStreamer:                   YES" not in cv2.getBuildInformation():
        raise SystemExit(
            "error: este OpenCV no trae GStreamer y la cámara de cable plano lo necesita. "
            "Corra el grabador con el Python del sistema: python3 jetson/grabar.py --csi"
        )
    return cv2.VideoCapture(tuberia, cv2.CAP_GSTREAMER), tuberia


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 jetson/grabar.py", description=__doc__.splitlines()[0])
    fuente = p.add_mutually_exclusive_group(required=True)
    fuente.add_argument("--csi", action="store_true", help="cámara de cable plano de la Jetson")
    fuente.add_argument("--usb", type=int, metavar="N", help="cámara USB número N")
    fuente.add_argument("--pipeline", metavar="TEXTO", help="tubería de GStreamer que termine en appsink")
    p.add_argument("--sensor", type=int, default=0, help="conector de la cámara de cable plano (0 o 1)")
    p.add_argument("--ancho", type=int, default=1280)
    p.add_argument("--alto", type=int, default=720)
    p.add_argument("--fps", type=int, default=60, help="cuadros por segundo que se le piden a la cámara")
    p.add_argument("--duracion", type=float, default=20.0, metavar="S", help="segundos de la ventana (20 por defecto)")
    p.add_argument("--nombre", default="torre")
    p.add_argument("--carpeta", default=str(CARPETA))
    args = p.parse_args(argv)

    captura, descripcion = _abrir(args)
    if not captura.isOpened():
        print(f"error: no se pudo abrir la cámara ({descripcion}). No se grabó nada.")
        return 2
    try:
        print(f"Grabando {args.duracion:.0f} s. Dé los cinco golpecitos, dejando oscilar la torre entre uno y otro.")
        informe = grabar(captura, args.carpeta, args.nombre, duracion_s=args.duracion, fps_nominal=float(args.fps))
    finally:
        captura.release()
    print(json.dumps({k: (str(v) if isinstance(v, Path) else v) for k, v in informe.items()}, ensure_ascii=False, indent=2))
    if not informe["aceptada"]:
        print(f"NO SIRVE PARA MEDIR: {informe['motivo']}")
        return 1
    print(f"Listo. Para medir: uv run python -m pulso.nodo --edificio ID --archivo {informe['video']} --zonas zonas.json --api URL")
    return 0


if __name__ == "__main__":
    sys.exit(main())
