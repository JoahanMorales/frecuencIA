"""Prueba real de qué sirve para las formas y qué para la frecuencia (docs/spikes/formas.md).

Corre tres opciones sobre el mismo video y mide tiempo por cuadro, memoria y error de
frecuencia en la máquina donde se ejecuta. Nada se estima: lo que no corre se reporta con
su error exacto.

  a  OpenCV (lo que ya trae el proyecto): contornos con GrabCut y seguimiento Lucas-Kanade.
  b  SAM 2.1 (segmentación de video de Meta): máscara por zona en cada cuadro.
  c  CoTracker3 (seguidor de puntos de Meta): los mismos puntos que sigue Lucas-Kanade.

La opción a corre con las dependencias del proyecto:

    uv run python scripts/probar_formas.py --solo a

Las opciones b y c necesitan `torch`, `sam2` y `cotracker` y sus pesos, que NO son
dependencias del proyecto ni van en el repositorio. Se instalan en un entorno aparte y se
le pasa la carpeta de pesos (los comandos exactos están en docs/spikes/formas.md):

    python scripts/probar_formas.py --pesos CARPETA --salida resultado.json

Cada opción corre en su propio proceso para que la memoria máxima sea la suya.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from pulso import formas, sintetico
from pulso.captura import abrir_fuente
from pulso.seguimiento import seguir
from pulso.sintetico import generar, parametros_caso
from pulso.zonas import cargar

SAM2_CONFIG = "configs/sam2.1/sam2.1_hiera_t.yaml"
SAM2_PESOS = "sam2.1_hiera_tiny.pt"
COTRACKER_PESOS = "scaled_online.pth"
MARCA = "RESULTADO_JSON "


def _memoria_maxima_mb():
    """Memoria residente máxima de este proceso, en MB, o None si el sistema no la da."""
    try:
        import resource
    except ImportError:  # Windows
        try:
            import psutil

            return round(psutil.Process().memory_info().peak_wset / 1e6, 1)
        except Exception:  # noqa: BLE001
            return None
    maxima = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS la da en bytes; Linux, en kilobytes.
    return round(maxima / (1e6 if sys.platform == "darwin" else 1e3), 1)


def _video(args):
    """(cuadros en gris, tiempos, zonas, frecuencia verdadera o None, descripción).

    Con el video sintético deja en `args.objetos` el rectángulo verdadero de cada objeto
    (pisos de abajo hacia arriba y después referencias); con uno grabado, None.
    """
    args.objetos = None
    if args.video == "sintetico":
        cambios = {"amplitud_px": args.amplitud_px}
        if args.ancho and args.alto:
            cambios.update(ancho=args.ancho, alto=args.alto)
        if args.camara_quieta:
            cambios.update(amplitud_camara_px=0.0, rotacion_camara_grados=0.0)
        video = generar(parametros_caso("sano", **cambios))
        p = video.verdad["parametros"]
        descripcion = (
            f"sintético «sano»: {len(video.cuadros)} cuadros de {p.ancho} × {p.alto}, torre a "
            f"{p.f_edificio_hz} Hz con {p.amplitud_px} px, cámara {p.amplitud_camara_px} px a {p.f_camara_hz} Hz"
        )
        # Las zonas del video van MARGEN pixeles por dentro del objeto dibujado.
        m = sintetico._MARGEN_ZONA
        zonas = video.verdad["zonas"]
        args.objetos = [
            (z["x"] - m, z["y"] - m, z["ancho"] + 2 * m, z["alto"] + 2 * m)
            for _, _, _, z in formas.lista_de_zonas(zonas)
        ]
        return video.cuadros, video.tiempos_s, zonas, float(p.f_edificio_hz), descripcion
    ruta = Path(args.video)
    if not args.zonas:
        raise SystemExit("un video real necesita --zonas (JSON con la forma del contrato)")
    cuadros, tiempos = [], []
    with abrir_fuente(archivo=ruta, validar=False) as fuente:
        for gris, t in fuente:
            cuadros.append(np.asarray(gris))
            tiempos.append(float(t))
    return np.stack(cuadros), np.asarray(tiempos), cargar(args.zonas), args.f_referencia_hz, f"archivo {ruta.name}"


def _iou(contornos, rectangulos, forma):
    """Parecido (intersección sobre unión, 0 a 1) de cada contorno con el objeto verdadero."""
    if rectangulos is None:
        return None
    salida = []
    for contorno, (x, y, w, h) in zip(contornos, rectangulos):
        if contorno is None:
            salida.append(None)
            continue
        dibujo = np.zeros(forma, np.uint8)
        cv2.fillPoly(dibujo, [np.rint(np.asarray(contorno["puntos_px"])).astype(np.int32)], 1)
        verdad = np.zeros(forma, np.uint8)
        verdad[y : y + h, x : x + w] = 1
        union = int((dibujo | verdad).sum())
        salida.append(round(int((dibujo & verdad).sum()) / union, 3) if union else None)
    return salida


def _error(f0, verdad):
    return None if f0 is None or verdad is None else round(abs(float(f0) - verdad), 4)


def _frecuencia(resultado, verdad):
    f0 = resultado.get("f0_hz")
    return {
        "f0_hz": None if f0 is None else round(float(f0), 4),
        "error_hz": _error(f0, verdad),
        "golpes_validos": resultado.get("golpes_validos"),
        "motivo": resultado.get("motivo"),
    }


def _dispositivos(pedido):
    if pedido != "auto":
        return [pedido]
    import torch

    lista = []
    if torch.cuda.is_available():
        lista.append("cuda")
    if torch.backends.mps.is_available():
        lista.append("mps")
    return [*lista, "cpu"]


def _memoria_gpu_mb(dispositivo):
    import torch

    if dispositivo == "mps":
        return round(torch.mps.driver_allocated_memory() / 1e6, 1)
    if dispositivo == "cuda":
        return round(torch.cuda.max_memory_allocated() / 1e6, 1)
    return None


# --- a: OpenCV ---


def opcion_a(cuadros, tiempos, zonas, verdad, args):
    n = len(cuadros)
    tiempos_contorno = {}
    contornos = {}
    for metodo in ("grabcut", "umbral"):
        t0 = time.perf_counter()
        contornos[metodo] = formas.contornos_de_zonas(cuadros[0], zonas, metodo)
        tiempos_contorno[metodo] = round(1000 * (time.perf_counter() - t0), 2)

    t0 = time.perf_counter()
    seguimiento = seguir(cuadros, zonas)
    ms_puntos = 1000 * (time.perf_counter() - t0) / n
    puntos = formas.frecuencia_desde_seguimiento(seguimiento, tiempos)

    t0 = time.perf_counter()
    borde = formas.frecuencia_por_borde(cuadros, tiempos, zonas)
    ms_borde = 1000 * (time.perf_counter() - t0) / n

    return {
        "instalado": True,
        "version": f"opencv {cv2.__version__}",
        "dispositivo": "cpu",
        "contornos_foto_ms": tiempos_contorno,
        "metodos_de_contorno": {m: [c["metodo"] for c in lista] for m, lista in contornos.items()},
        "vertices": {m: [len(c["puntos_px"]) for c in lista] for m, lista in contornos.items()},
        "iou_contra_el_objeto": {m: _iou(lista, args.objetos, cuadros[0].shape) for m, lista in contornos.items()},
        "puntos_seguidos": int(sum(z["puntos_iniciales"] for z in seguimiento["pisos"] + seguimiento["referencias"])),
        "ms_por_cuadro": round(ms_puntos, 3),
        "frecuencia_puntos": _frecuencia(puntos, verdad),
        "borde_ms_por_cuadro": round(ms_borde, 3),
        "frecuencia_borde": _frecuencia(borde, verdad),
    }


# --- b: SAM 2.1 ---


def _correr_sam2(cuadros, tiempos, zonas, verdad, pesos, dispositivo, objetos, estado_en_cpu=False):
    import torch
    from sam2.build_sam import build_sam2_video_predictor

    lista = formas.lista_de_zonas(zonas)
    n = len(cuadros)
    t0 = time.perf_counter()
    predictor = build_sam2_video_predictor(SAM2_CONFIG, str(pesos), device=dispositivo)
    carga_s = time.perf_counter() - t0
    with tempfile.TemporaryDirectory() as carpeta:
        # SAM 2 lee el video como una carpeta de JPEG numerados.
        for k, cuadro in enumerate(cuadros):
            cv2.imwrite(str(Path(carpeta) / f"{k:05d}.jpg"), cuadro, [cv2.IMWRITE_JPEG_QUALITY, 98])
        with torch.inference_mode():
            t0 = time.perf_counter()
            estado = predictor.init_state(
                video_path=carpeta, offload_video_to_cpu=True, offload_state_to_cpu=estado_en_cpu
            )
            preparar_s = time.perf_counter() - t0
            for i, (_, _, _, z) in enumerate(lista):
                caja = [z["x"], z["y"], z["x"] + z["ancho"], z["y"] + z["alto"]]
                predictor.add_new_points_or_box(estado, frame_idx=0, obj_id=i, box=caja)
            series = np.full((len(lista), n), np.nan)
            primeras = {}
            t0 = time.perf_counter()
            for k, ids, logits in predictor.propagate_in_video(estado):
                mascaras = (logits[:, 0] > 0).cpu().numpy().astype(np.uint8)
                for i, mascara in zip(ids, mascaras):
                    if k == 0:
                        primeras[i] = mascara
                    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                    if contornos:
                        m = cv2.moments(max(contornos, key=cv2.contourArea))
                        if m["m00"] > 0:
                            series[i, k] = m["m10"] / m["m00"]
            propagar_s = time.perf_counter() - t0
    tipos = [tipo for _, tipo, _, _ in lista]
    pisos = series[[i for i, t in enumerate(tipos) if t == "piso"]]
    referencias = series[[i for i, t in enumerate(tipos) if t == "referencia"]]
    frecuencia = formas.frecuencia_desde_series(pisos, referencias, tiempos)
    contornos = [
        formas.contorno_de_mascara(primeras[i], zona_id, tipo, piso) if i in primeras else None
        for i, (zona_id, tipo, piso, _) in enumerate(lista)
    ]
    return {
        "dispositivo": dispositivo,
        "estado_en_cpu": bool(estado_en_cpu),
        "objetos": len(lista),
        "carga_del_modelo_s": round(carga_s, 2),
        "preparar_video_s": round(preparar_s, 2),
        "ms_por_cuadro": round(1000 * propagar_s / n, 2),
        "cuadros_sin_mascara": int(np.isnan(series).any(axis=0).sum()),
        "contornos_validos": int(sum(c is not None for c in contornos)),
        "area_px2": [None if c is None else c["area_px2"] for c in contornos],
        "iou_contra_el_objeto": _iou(contornos, objetos, cuadros[0].shape),
        "frecuencia_mascara": _frecuencia(frecuencia, verdad),
        "memoria_gpu_mb": _memoria_gpu_mb(dispositivo),
    }


def opcion_b(cuadros, tiempos, zonas, verdad, args):
    try:
        import sam2  # noqa: F401
        import torch
    except ImportError as error:
        return {"instalado": False, "no_se_corrio": f"{type(error).__name__}: {error}"}
    pesos = Path(args.pesos or ".") / SAM2_PESOS
    if not pesos.is_file():
        return {"instalado": True, "no_se_corrio": f"faltan los pesos {pesos.name} en --pesos"}
    intentos = []
    for dispositivo in _dispositivos(args.dispositivo):
        try:
            resultado = _correr_sam2(
                cuadros, tiempos, zonas, verdad, pesos, dispositivo, args.objetos, args.sam2_estado_en_cpu
            )
        except Exception as error:  # noqa: BLE001  el error exacto va al informe
            intentos.append({"dispositivo": dispositivo, "error": f"{type(error).__name__}: {error}"[:600]})
            continue
        return {
            "instalado": True,
            "version": f"sam2 (SAM 2.1 hiera tiny), torch {torch.__version__}",
            **resultado,
            "intentos_fallidos": intentos,
        }
    return {"instalado": True, "no_se_corrio": "falló en todos los dispositivos", "intentos_fallidos": intentos}


# --- c: CoTracker3 ---


def _correr_cotracker(cuadros, tiempos, zonas, verdad, pesos, dispositivo):
    import torch
    from cotracker.predictor import CoTrackerOnlinePredictor

    n = len(cuadros)
    # Los mismos puntos de partida que elige el motor (esquinas dentro de cada zona).
    inicio = seguir(cuadros[:2], zonas)
    zonas_seguidas = inicio["pisos"] + inicio["referencias"]
    puntos0 = [np.asarray(z["puntos"][0], np.float32) for z in zonas_seguidas]
    cortes = np.cumsum([0] + [len(p) for p in puntos0])
    consultas = np.concatenate(puntos0)
    consultas = np.hstack([np.zeros((len(consultas), 1), np.float32), consultas])

    t0 = time.perf_counter()
    modelo = CoTrackerOnlinePredictor(checkpoint=str(pesos)).to(dispositivo)
    carga_s = time.perf_counter() - t0
    video = torch.from_numpy(np.repeat(cuadros[:, None], 3, axis=1)[None]).float()  # 1, T, 3, alto, ancho
    q = torch.from_numpy(consultas)[None].to(dispositivo)
    paso = modelo.step
    t0 = time.perf_counter()
    modelo(video_chunk=video[:, : 2 * paso].to(dispositivo), is_first_step=True, queries=q)
    trazas = None
    for i in range(0, n - paso, paso):
        trazas, _ = modelo(video_chunk=video[:, i : i + 2 * paso].to(dispositivo))
    seguir_s = time.perf_counter() - t0
    trazas = trazas[0].float().cpu().numpy()  # T, N, 2
    if trazas.shape[0] != n:
        raise RuntimeError(f"CoTracker devolvió {trazas.shape[0]} cuadros y el video tiene {n}")

    def zona(i, original):
        puntos = trazas[:, cortes[i] : cortes[i + 1]].astype(float)
        vivos = np.isfinite(puntos).all(axis=(0, 2))
        return {**original, "puntos": puntos, "vivos": vivos, "perdida": not vivos.any()}

    n_pisos = len(inicio["pisos"])
    seguimiento = {
        "cuadros": n,
        "pisos": [zona(i, z) for i, z in enumerate(inicio["pisos"])],
        "referencias": [zona(n_pisos + i, z) for i, z in enumerate(inicio["referencias"])],
    }
    frecuencia = formas.frecuencia_desde_seguimiento(seguimiento, tiempos)
    return {
        "dispositivo": dispositivo,
        "puntos_seguidos": len(consultas),
        "ventana_cuadros": int(2 * paso),
        "carga_del_modelo_s": round(carga_s, 2),
        "ms_por_cuadro": round(1000 * seguir_s / n, 2),
        "frecuencia_puntos": _frecuencia(frecuencia, verdad),
        "memoria_gpu_mb": _memoria_gpu_mb(dispositivo),
    }


def opcion_c(cuadros, tiempos, zonas, verdad, args):
    try:
        import cotracker  # noqa: F401
        import torch
    except ImportError as error:
        return {"instalado": False, "no_se_corrio": f"{type(error).__name__}: {error}"}
    pesos = Path(args.pesos or ".") / COTRACKER_PESOS
    if not pesos.is_file():
        return {"instalado": True, "no_se_corrio": f"faltan los pesos {pesos.name} en --pesos"}
    intentos = []
    for dispositivo in _dispositivos(args.dispositivo):
        try:
            resultado = _correr_cotracker(cuadros, tiempos, zonas, verdad, pesos, dispositivo)
        except Exception as error:  # noqa: BLE001  el error exacto va al informe
            intentos.append({"dispositivo": dispositivo, "error": f"{type(error).__name__}: {error}"[:600]})
            continue
        return {
            "instalado": True,
            "version": f"cotracker3 online (scaled), torch {torch.__version__}",
            **resultado,
            "intentos_fallidos": intentos,
        }
    return {"instalado": True, "no_se_corrio": "falló en todos los dispositivos", "intentos_fallidos": intentos}


OPCIONES = {"a": opcion_a, "b": opcion_b, "c": opcion_c}


def _una(args):
    cuadros, tiempos, zonas, verdad, descripcion = _video(args)
    if args.cuadros and args.cuadros < len(cuadros):
        cuadros, tiempos = cuadros[: args.cuadros], tiempos[: args.cuadros]
        descripcion += f"; solo los primeros {args.cuadros} cuadros ({tiempos[-1] - tiempos[0]:.1f} s)"
    base_mb = _memoria_maxima_mb()
    t0 = time.perf_counter()
    resultado = OPCIONES[args.opcion](cuadros, tiempos, zonas, verdad, args)
    resultado.update(
        total_s=round(time.perf_counter() - t0, 2),
        memoria_con_el_video_cargado_mb=base_mb,
        memoria_maxima_mb=_memoria_maxima_mb(),
        video=descripcion,
        cuadros=len(cuadros),
    )
    print(MARCA + json.dumps(resultado, ensure_ascii=False))


def _maquina():
    datos = {
        "sistema": f"{platform.system()} {platform.release()}",
        "procesador": platform.processor() or platform.machine(),
        "arquitectura": platform.machine(),
        "python": platform.python_version(),
    }
    if sys.platform == "darwin":
        for clave, nombre in (("machdep.cpu.brand_string", "chip"), ("hw.memsize", "memoria_bytes"), ("hw.ncpu", "nucleos")):
            try:
                datos[nombre] = subprocess.run(
                    ["sysctl", "-n", clave], capture_output=True, text=True, check=True
                ).stdout.strip()
            except (OSError, subprocess.CalledProcessError):
                pass
    return datos


def _parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--video", default="sintetico", help="«sintetico» o la ruta de un video grabado")
    parser.add_argument("--zonas", help="JSON de zonas del contrato (obligatorio con un video grabado)")
    parser.add_argument("--f-referencia-hz", type=float, help="frecuencia de referencia de un video grabado")
    parser.add_argument("--amplitud-px", type=float, default=1.5, help="amplitud de la torre sintética (0.2 a 2)")
    parser.add_argument("--camara-quieta", action="store_true", help="video sintético sin movimiento de cámara")
    parser.add_argument("--ancho", type=int, help="ancho del video sintético")
    parser.add_argument("--alto", type=int, help="alto del video sintético")
    parser.add_argument("--cuadros", type=int, help="usar solo los primeros N cuadros")
    parser.add_argument(
        "--sam2-estado-en-cpu", action="store_true", help="SAM 2 guarda su memoria por cuadro en RAM y no en la GPU"
    )
    parser.add_argument("--pesos", help="carpeta con los pesos de SAM 2.1 y CoTracker3 (fuera del repo)")
    parser.add_argument("--dispositivo", default="auto", choices=["auto", "cpu", "mps", "cuda"])
    parser.add_argument("--solo", default="a,b,c", help="opciones a correr, separadas por comas")
    parser.add_argument("--salida", help="archivo JSON donde guardar el resultado")
    parser.add_argument("--opcion", choices=sorted(OPCIONES), help=argparse.SUPPRESS)
    return parser


def main(argv=None):
    args = _parser().parse_args(argv)
    if args.opcion:
        _una(args)
        return 0
    propios = sys.argv[1:] if argv is None else list(argv)
    resultados = {}
    for opcion in [o.strip() for o in args.solo.split(",") if o.strip()]:
        if opcion not in OPCIONES:
            raise SystemExit(f"opción desconocida: {opcion}")
        proceso = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), *propios, "--opcion", opcion],
            stdout=subprocess.PIPE,  # el avance de los modelos (stderr) se deja pasar
            text=True,
            check=False,
        )
        linea = next((x for x in proceso.stdout.splitlines() if x.startswith(MARCA)), None)
        if linea is None:
            cola = " | ".join(proceso.stdout.strip().splitlines()[-3:])
            resultados[opcion] = {"no_se_corrio": f"el proceso terminó con código {proceso.returncode}. {cola}".strip()}
        else:
            resultados[opcion] = json.loads(linea[len(MARCA) :])
        print(f"--- opción {opcion} ---")
        print(json.dumps(resultados[opcion], ensure_ascii=False, indent=2))
    salida = {"maquina": _maquina(), "argumentos": propios, "resultados": resultados}
    if args.salida:
        Path(args.salida).write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
