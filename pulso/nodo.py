"""Nodo de campo por línea de comandos: mide y envía solo números (IDEA.md §4 plan B, §5 privacidad).

    python -m pulso.nodo --edificio ID (--camara N | --archivo RUTA | --sintetico sano|danado)
                         [--zonas zonas.json] --api URL [--linea-base]
    python -m pulso.nodo --reenviar --api URL

Por la red solo salen números: la Medicion del contrato (series, espectro, resultado). Ningún
cuadro ni video sale de esta máquina. Si la API no responde, la medición se guarda en una
carpeta local y `--reenviar` la manda después.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from pulso.captura import ErrorCaptura, abrir_fuente
from pulso.medir import medir
from pulso.sintetico import generar, parametros_caso
from pulso.zonas import cargar

CARPETA_PENDIENTES = "nodo_pendientes"
ESPERA_API_S = 10.0
CASOS_SINTETICOS = {"sano": "sano", "danado": "rojo"}


def _ahora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _fecha_del_archivo(ruta):
    """Fecha de grabación del archivo: la última vez que se escribió (UTC)."""
    return datetime.fromtimestamp(Path(ruta).stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parser():
    p = argparse.ArgumentParser(
        prog="python -m pulso.nodo",
        description="Mide la frecuencia natural de una torre y envía solo números a la API.",
    )
    p.add_argument("--edificio", help="id del edificio que se mide")
    fuente = p.add_mutually_exclusive_group()
    fuente.add_argument("--camara", type=int, metavar="N", help="número de la cámara")
    fuente.add_argument("--archivo", metavar="RUTA", help="video grabado (junto a él, su CSV de tiempos y sus zonas)")
    fuente.add_argument("--sintetico", choices=sorted(CASOS_SINTETICOS), help="video de prueba, para ensayar sin cámara")
    p.add_argument("--zonas", metavar="JSON", help="zonas del contrato; con --archivo, por defecto el JSON junto al video")
    p.add_argument("--api", required=True, metavar="URL", help="dirección de la API, p. ej. http://localhost:8000")
    p.add_argument("--linea-base", action="store_true", help="si la medición es aceptada, fíjala como línea base")
    p.add_argument("--duracion", type=float, default=20.0, metavar="S", help="segundos de la ventana (20 por defecto)")
    p.add_argument("--reenviar", action="store_true", help="manda las mediciones guardadas por falta de red")
    p.add_argument("--pendientes", default=CARPETA_PENDIENTES, metavar="CARPETA", help="dónde se guardan las no enviadas")
    return p


def _zonas_junto_al_video(ruta):
    ruta = Path(ruta)
    for candidata in (ruta.with_name(ruta.stem + ".zonas.json"), ruta.with_name("zonas.json")):
        if candidata.exists():
            return candidata
    raise ValueError(
        f"no hay zonas junto a {ruta.name}: guárdelas como {ruta.stem}.zonas.json o use --zonas"
    )


def _linea_base_hz(cliente, edificio):
    """f0 de la línea base del edificio, o None si no hay o la API no responde. 404 lanza ValueError."""
    try:
        respuesta = cliente.get(f"/api/edificios/{edificio}")
    except httpx.TransportError:
        print("aviso: la API no responde; se mide sin línea base y se guardará si no se puede enviar")
        return None
    if respuesta.status_code == 404:
        raise ValueError(_detalle(respuesta))
    if respuesta.status_code != 200:
        return None
    datos = respuesta.json()
    for medicion in datos.get("mediciones", []):
        if medicion.get("id") == datos.get("linea_base_id") and medicion.get("f0_hz"):
            return float(medicion["f0_hz"])
    return None


def _detalle(respuesta):
    try:
        detalle = respuesta.json().get("detail")
    except ValueError:
        detalle = None
    return detalle if isinstance(detalle, str) else f"la API respondió {respuesta.status_code}"


def _guardar(carpeta, edificio, cuerpo, linea_base):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{edificio}-{int(time.time() * 1000)}.json"
    ruta.write_text(
        json.dumps({"cuerpo": cuerpo, "linea_base": bool(linea_base)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return ruta


def _enviar(cliente, cuerpo, linea_base):
    """POST de la medición y, si se pide, de su línea base. Devuelve (id, texto de aviso)."""
    respuesta = cliente.post("/api/mediciones", json=cuerpo)
    if respuesta.status_code != 201:
        raise httpx.HTTPStatusError(_detalle(respuesta), request=respuesta.request, response=respuesta)
    medicion_id = respuesta.json().get("id")
    aviso = ""
    if linea_base and cuerpo.get("aceptada"):
        r = cliente.post(f"/api/edificios/{cuerpo['edificio_id']}/linea-base", json={"medicion_id": medicion_id})
        aviso = " · línea base fijada" if r.status_code == 200 else f" · no se pudo fijar la línea base: {_detalle(r)}"
    return medicion_id, aviso


def _linea(cuerpo, resultado_envio):
    if cuerpo["aceptada"]:
        f = f"f0 {cuerpo['f0_hz']:.3f} ± {cuerpo['incertidumbre_hz']:.3f} Hz · calidad {cuerpo['calidad']:.2f}"
        estado = "ACEPTADA"
    else:
        f = f"motivo: {cuerpo['motivo_rechazo']}"
        estado = "RECHAZADA"
    return f"{cuerpo['edificio_id']} · {estado} · {f} · {cuerpo['golpes_validos']} golpes válidos · {resultado_envio}"


def _reenviar(cliente, carpeta):
    pendientes = sorted(Path(carpeta).glob("*.json"))
    if not pendientes:
        print(f"no hay mediciones guardadas en {carpeta}")
        return 0
    fallos = 0
    for ruta in pendientes:
        guardada = json.loads(ruta.read_text(encoding="utf-8"))
        try:
            medicion_id, aviso = _enviar(cliente, guardada["cuerpo"], guardada.get("linea_base"))
        except (httpx.TransportError, httpx.HTTPStatusError) as error:
            fallos += 1
            print(f"{ruta.name}: no se pudo reenviar ({error}); sigue guardada")
            continue
        ruta.unlink()
        print(f"{ruta.name}: enviada ({medicion_id}){aviso}")
    return 1 if fallos else 0


def main(argv=None, transporte=None):
    """Punto de entrada. `transporte` permite probar con un transporte falso de httpx."""
    args = _parser().parse_args(argv)
    with httpx.Client(base_url=args.api, timeout=ESPERA_API_S, transport=transporte) as cliente:
        if args.reenviar:
            return _reenviar(cliente, args.pendientes)
        if not args.edificio or (args.camara is None and not args.archivo and not args.sintetico):
            print("error: indique --edificio y una fuente (--camara N, --archivo RUTA o --sintetico sano|danado)")
            return 2
        try:
            return _medir_y_enviar(args, cliente)
        except (ValueError, ErrorCaptura) as error:
            print(f"error: {error}")
            return 2


def _medir_y_enviar(args, cliente):
    f_base = None if args.linea_base else _linea_base_hz(cliente, args.edificio)
    if args.sintetico:
        video = generar(parametros_caso(CASOS_SINTETICOS[args.sintetico], modo_camara="aleatorio"))
        zonas = cargar(args.zonas) if args.zonas else video.verdad["zonas"]
        origen, fuente, tomada_en = "sintetico", video, _ahora()
        resultado = medir(fuente, zonas, duracion_s=args.duracion, f_base_hz=f_base)
    else:
        if args.archivo:
            zonas = cargar(args.zonas or _zonas_junto_al_video(args.archivo))
            origen, tomada_en = "archivo", _fecha_del_archivo(args.archivo)
            fuente = abrir_fuente(archivo=args.archivo)
        else:
            if not args.zonas:
                raise ValueError("con --camara indique las zonas con --zonas zonas.json")
            zonas = cargar(args.zonas)
            origen, tomada_en = "camara", _ahora()
            fuente = abrir_fuente(camara=args.camara)
        resultado = medir(fuente, zonas, duracion_s=args.duracion, f_base_hz=f_base)

    if not resultado.get("fps_real") or not resultado.get("duracion_s"):
        # El contrato exige fps_real y duracion_s mayores que 0: esto no se puede enviar.
        print(f"no se envió: {resultado['motivo_rechazo']}")
        return 1
    cuerpo = {
        "edificio_id": args.edificio,
        "tomada_en": tomada_en,
        "origen": origen,
        "demo_data": origen == "sintetico",
        **resultado,
    }
    try:
        medicion_id, aviso = _enviar(cliente, cuerpo, args.linea_base)
    except (httpx.TransportError, httpx.HTTPStatusError) as error:
        ruta = _guardar(args.pendientes, args.edificio, cuerpo, args.linea_base)
        print(_linea(cuerpo, f"NO ENVIADA ({error})"))
        print(f"Guardada en {ruta}. Para reenviarla: python -m pulso.nodo --reenviar --api {args.api}"
              + (f" --pendientes {args.pendientes}" if args.pendientes != CARPETA_PENDIENTES else ""))
        return 1
    print(_linea(cuerpo, f"enviada ({medicion_id}){aviso}"))
    if args.linea_base and not cuerpo["aceptada"]:
        print("no se fijó la línea base: la medición fue rechazada; repita la medición")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
