"""Arranca la demo de Pulso Urbano con un solo comando (igual en macOS, Linux y Windows).

    uv run python scripts/demo.py                      # cámara 0, abre el navegador en #/mapa
    uv run python scripts/demo.py --archivo RUTA       # plan B: un video grabado
    uv run python scripts/demo.py --reiniciar          # base limpia con las maquetas
    uv run python scripts/demo.py --comprobar          # revisa cámara, cuadros por segundo y luz
    uv run python scripts/demo.py --comprobar --sin-camara

Sin comandos de shell: todo con `subprocess` y listas de argumentos.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"
DIST = WEB / "dist"
MODULOS = ("fastapi", "uvicorn", "numpy", "scipy", "cv2", "pydantic_settings")
# Lo que la cámara tiene que alcanzar (los mismos números que el motor, en pulso/config.py).
SEGUNDOS_DE_PRUEBA = 3.0
BRILLO_MINIMO = 40.0
ESPERA_SERVIDOR_S = 30.0

sys.path.insert(0, str(RAIZ))


def _ok(texto: str) -> None:
    print(f"  OK     {texto}")


def _falla(texto: str, que_hacer: str) -> None:
    print(f"  FALLA  {texto}\n         → {que_hacer}")


# --- Dependencias y web ---


def comprobar_dependencias(con_web: bool) -> bool:
    bien = True
    for nombre in MODULOS:
        try:
            importlib.import_module(nombre)
        except ImportError:
            _falla(f"falta el módulo de Python «{nombre}»", "corra `uv sync` en la raíz del repositorio")
            bien = False
    if bien:
        _ok("módulos de Python")
    if con_web and not DIST.is_dir() and shutil.which("npm") is None:
        _falla("no hay `web/dist` ni Node.js para construirlo", "instale Node.js 22 o posterior")
        bien = False
    return bien


def _mas_reciente(carpeta: Path) -> float:
    return max((p.stat().st_mtime for p in carpeta.rglob("*") if p.is_file()), default=0.0)


def construir_web() -> bool:
    """Construye `web/dist` si no existe o si el código de la web es más nuevo."""
    fuentes = [WEB / "src", WEB / "public", WEB / "index.html"]
    nuevo = max(
        (_mas_reciente(f) if f.is_dir() else f.stat().st_mtime for f in fuentes if f.exists()),
        default=0.0,
    )
    if DIST.is_dir() and _mas_reciente(DIST) >= nuevo:
        _ok("la web ya está construida")
        return True
    npm = shutil.which("npm")
    if npm is None:
        _falla("hace falta construir la web y no está npm", "instale Node.js 22 o posterior")
        return False
    if not (WEB / "node_modules").is_dir():
        print("  ...    instalando dependencias de la web (una sola vez)")
        if subprocess.run([npm, "--prefix", str(WEB), "ci"], cwd=RAIZ, check=False).returncode != 0:
            _falla("`npm ci` falló", "revise la conexión o corra `npm --prefix web ci` a mano")
            return False
    print("  ...    construyendo la web")
    if subprocess.run([npm, "--prefix", str(WEB), "run", "build"], cwd=RAIZ, check=False).returncode != 0:
        _falla("el build de la web falló", "corra `npm --prefix web run build` y lea el error")
        return False
    _ok("web construida")
    return True


# --- Base de datos y zonas ---


def _ruta_bd() -> Path:
    from app.config import obtener_config

    return obtener_config().ruta_bd_absoluta


def reiniciar_base() -> None:
    """Borra la base: al arrancar, la app la vuelve a crear con las maquetas."""
    ruta = _ruta_bd()
    for archivo in (ruta, ruta.with_name(ruta.name + "-wal"), ruta.with_name(ruta.name + "-shm")):
        if archivo.exists():
            archivo.unlink()
    _ok(f"base reiniciada ({ruta.name}); al arrancar vuelve con las maquetas")


def _zonas_junto_al_video(video: Path) -> Path | None:
    for candidata in (video.with_name(video.stem + ".zonas.json"), video.with_name("zonas.json")):
        if candidata.exists():
            return candidata
    return None


def preparar_archivo(video: Path) -> bool:
    """Plan B: comprueba el video y deja sus zonas como las del nodo local."""
    if not video.is_file():
        _falla(f"no existe el video {video}", "revise la ruta de --archivo")
        return False
    zonas = _zonas_junto_al_video(video)
    if zonas is None:
        _falla(
            f"no hay zonas junto a {video.name}",
            f"guárdelas como {video.stem}.zonas.json o márquelas en la pantalla «Tomar pulso»",
        )
        return True  # se pueden marcar en la pantalla
    datos = json.loads(zonas.read_text(encoding="utf-8"))
    destino = _ruta_bd().parent / "zonas_nodo.json"  # donde las guarda app/services/nodo_local.py
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _ok(f"zonas del video cargadas desde {zonas.name}")
    return True


# --- Comprobación de cámara ---


def comprobar_motor() -> bool:
    """Mide el video sintético con el motor real: prueba la tubería sin cámara."""
    from pulso.medir import medir
    from pulso.sintetico import generar, parametros_caso

    video = generar(parametros_caso("sano"))
    resultado = medir(video, video.verdad["zonas"], duracion_s=20)
    if resultado["aceptada"]:
        _ok(f"motor de medición (video sintético: {resultado['f0_hz']:.2f} Hz, rotulado como demo)")
        return True
    _falla(f"el motor rechazó el video sintético: {resultado['motivo_rechazo']}", "corra `bash .uak/bin/smoke`")
    return False


def comprobar_camara(camara: int | None, archivo: Path | None) -> bool:
    import numpy as np

    from pulso import config
    from pulso.captura import ErrorCaptura, abrir_fuente

    nombre = f"el video {archivo.name}" if archivo else f"la cámara {camara}"
    try:
        fuente = abrir_fuente(archivo=archivo, validar=False) if archivo else abrir_fuente(camara=camara, validar=False)
    except (ErrorCaptura, ValueError, OSError) as error:
        _falla(f"no abre {nombre}: {error}", "conecte la cámara, ciérrela en otras apps y repita")
        return False
    brillos, inicio, cuadros = [], None, 0
    try:
        with fuente:
            for gris, t in fuente:
                inicio = t if inicio is None else inicio
                brillos.append(float(np.mean(gris)))
                cuadros += 1
                if t - inicio >= SEGUNDOS_DE_PRUEBA:
                    break
            fps, hueco_ms = fuente.fps_real, fuente.hueco_max_ms
    except ErrorCaptura as error:
        _falla(f"{nombre} dejó de entregar cuadros: {error}", "revise el cable y repita")
        return False
    if cuadros < 2:
        _falla(f"{nombre} no entregó cuadros", "revise que no la use otra aplicación")
        return False
    bien = True
    if fps is None or fps < config.FPS_MINIMO:
        _falla(
            f"{nombre}: {fps or 0:.1f} cuadros por segundo (se necesitan {config.FPS_MINIMO:g})",
            "más luz y exposición fija; baje la resolución si hace falta",
        )
        bien = False
    else:
        _ok(f"{nombre}: {fps:.1f} cuadros por segundo")
    if hueco_ms is not None and hueco_ms > config.HUECO_MAXIMO_S * 1000:
        _falla(f"huecos de {hueco_ms:.0f} ms entre cuadros", "cierre otros programas y repita")
        bien = False
    brillo = float(np.median(brillos))
    if brillo < BRILLO_MINIMO:
        _falla(f"poca luz (brillo {brillo:.0f} de 255)", "encienda una lámpara de frente a la torre")
        bien = False
    else:
        _ok(f"luz suficiente (brillo {brillo:.0f} de 255)")
    return bien


# --- Servidor ---


def _esperar_salud(url: str, proceso: subprocess.Popen) -> bool:
    limite = time.monotonic() + ESPERA_SERVIDOR_S
    while time.monotonic() < limite:
        if proceso.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=2) as respuesta:
                if respuesta.status == 200:
                    return True
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(0.3)
    return False


def _interrumpir(*_):
    raise KeyboardInterrupt


def arrancar(args) -> int:
    entorno = {**os.environ, "NODO_LOCAL": "on"}
    if args.archivo:
        entorno["FUENTE_ARCHIVO"] = str(args.archivo.resolve())
    url = f"http://127.0.0.1:{args.puerto}"
    comando = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(args.puerto)]
    print(f"\nArrancando en {url} (Ctrl+C para terminar)")
    proceso = subprocess.Popen(comando, cwd=RAIZ, env=entorno)
    # Terminar el script (Ctrl+C o una señal de término) también detiene el servidor.
    signal.signal(signal.SIGTERM, _interrumpir)
    try:
        if not _esperar_salud(url, proceso):
            _falla("el servidor no respondió", f"¿otro programa usa el puerto {args.puerto}? pruebe --puerto 8010")
            return 1
        destino = f"{url}/#/mapa"
        _ok(f"servidor listo: {destino}")
        if not args.sin_navegador:
            webbrowser.open(destino)
        return proceso.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        if proceso.poll() is None:
            proceso.terminate()
            try:
                proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proceso.kill()


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Arranca la demo de Pulso Urbano.")
    p.add_argument("--archivo", type=Path, help="plan B: medir con un video grabado en vez de la cámara")
    p.add_argument("--reiniciar", action="store_true", help="deja la base limpia, solo con las maquetas")
    p.add_argument("--comprobar", action="store_true", help="revisa dependencias, cámara, cuadros por segundo y luz, y sale")
    p.add_argument("--sin-camara", action="store_true", help="con --comprobar: no abre la cámara (prueba el motor con el video sintético)")
    p.add_argument("--camara", type=int, default=0, help="índice de la cámara para --comprobar (0 por defecto)")
    p.add_argument("--puerto", type=int, default=8000)
    p.add_argument("--sin-navegador", action="store_true", help="no abre el navegador")
    return p


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    print("Pulso Urbano · demo")
    if args.comprobar:
        bien = comprobar_dependencias(con_web=False) and comprobar_motor()
        if args.archivo:
            bien = comprobar_camara(None, args.archivo) and bien
        elif args.sin_camara:
            print("  --     sin cámara: no se revisan cámara, cuadros por segundo ni luz")
        else:
            bien = comprobar_camara(args.camara, None) and bien
        print("\nTodo listo." if bien else "\nCorrija lo marcado con FALLA y vuelva a comprobar.")
        return 0 if bien else 1

    if not comprobar_dependencias(con_web=True) or not construir_web():
        return 1
    if args.reiniciar:
        reiniciar_base()
    if args.archivo and not preparar_archivo(args.archivo):
        return 1
    return arrancar(args)


if __name__ == "__main__":
    sys.exit(main())
