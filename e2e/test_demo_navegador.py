"""Recorrido de la demo en un navegador real (IDEA.md §4, pasos 1 a 5).

Playwright a 1280×720 con movimiento reducido contra la app real; el nodo local mide los
videos sintéticos (rotulados como demostración). Un solo recorrido alimenta las dos pruebas.
Con `CAPTURAS_DEMO=1` las capturas y los tiempos se guardan en `docs/demo/capturas/`.
"""

import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
import pytest
import uvicorn
from fastapi.staticfiles import StaticFiles
from playwright.sync_api import Error as ErrorPlaywright
from playwright.sync_api import expect, sync_playwright

from app.config import obtener_config
from app.main import app
from app.services import nodo_local, redaccion

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"
CAPTURAS = RAIZ / "docs" / "demo" / "capturas"
ANCHO, ALTO = 1280, 720
ESPERA_MEDICION_MS = 180_000
TORRE = "Torre A · maqueta"


def _web_construida() -> Path:
    """`web/dist`, construyéndolo si falta."""
    dist = WEB / "dist"
    if not (dist / "index.html").is_file():
        npm = shutil.which("npm")
        if npm is None:
            raise RuntimeError("no hay web/dist ni npm para construirlo: instale Node.js 22 o posterior")
        if not (WEB / "node_modules" / ".bin").is_dir():
            subprocess.run([npm, "--prefix", str(WEB), "ci", "--no-audit", "--no-fund"], cwd=RAIZ, check=True)
        subprocess.run([npm, "--prefix", str(WEB), "run", "build"], cwd=RAIZ, check=True)
    # `app.main` solo monta la web si ya existía al importarse.
    if not any(getattr(r, "name", None) == "web" for r in app.routes):
        app.mount("/", StaticFiles(directory=dist, html=True), name="web")
    return dist


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def servidor(tmp_path_factory):
    """La app real en un hilo, con base temporal, nodo local sintético e informe por plantilla."""
    _web_construida()
    carpeta = tmp_path_factory.mktemp("demo")
    with pytest.MonkeyPatch.context() as entorno:
        entorno.setenv("RUTA_BD", str(carpeta / "pulso.sqlite3"))
        entorno.setenv("NODO_LOCAL", "on")
        entorno.setenv("DEMO_MODE", "true")
        entorno.delenv("ANTHROPIC_API_KEY", raising=False)
        entorno.setattr(redaccion, "ARCHIVO_ENV", carpeta / "no-existe.env")
        obtener_config.cache_clear()
        nodo_local.reiniciar(nodo_local.ProveedorSintetico("sano"))
        puerto = _puerto_libre()
        uv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="warning"))
        hilo = threading.Thread(target=uv.run, daemon=True)
        hilo.start()
        url = f"http://127.0.0.1:{puerto}"
        limite = time.monotonic() + 15
        while time.monotonic() < limite:
            try:
                if httpx.get(f"{url}/api/health", timeout=1).status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.05)
        else:
            uv.should_exit = True
            raise RuntimeError("la app no arrancó en 15 s")
        yield url
        nodo_local.esperar(120)
        uv.should_exit = True
        hilo.join(timeout=10)
        nodo_local.reiniciar()
    obtener_config.cache_clear()


def _aviso(pagina) -> dict:
    """Dónde quedó el aviso de tamizaje del armazón, y qué dice."""
    aviso = pagina.locator(".aviso-tamizaje").first
    expect(aviso).to_be_visible()
    return {"caja": aviso.bounding_box(), "texto": aviso.inner_text()}


def _tomar_pulso(pagina) -> None:
    """Pantalla «Tomar pulso»: elige la torre, mide y espera el resultado."""
    expect(pagina.get_by_role("heading", name="Tomar pulso")).to_be_visible()
    pagina.get_by_role("combobox").select_option(label=TORRE)
    pagina.get_by_role("button", name="Tomar pulso", exact=True).click()
    expect(pagina.get_by_role("button", name="Ver en el mapa")).to_be_visible(timeout=ESPERA_MEDICION_MS)


@pytest.fixture(scope="module")
def recorrido(servidor, tmp_path_factory):
    """Recorre la demo una vez y devuelve lo que vio en cada paso."""
    carpeta = CAPTURAS if os.environ.get("CAPTURAS_DEMO") == "1" else tmp_path_factory.mktemp("capturas")
    carpeta.mkdir(parents=True, exist_ok=True)
    api = httpx.Client(base_url=servidor, timeout=20.0)
    pasos: dict[str, dict] = {}
    visto: dict = {"pasos": pasos, "carpeta": carpeta}

    with sync_playwright() as p:
        try:
            navegador = p.chromium.launch()
        except ErrorPlaywright:
            # Primera vez en esta máquina: se descarga el Chromium de Playwright y se reintenta.
            subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
            navegador = p.chromium.launch()
        contexto = navegador.new_context(
            viewport={"width": ANCHO, "height": ALTO}, reduced_motion="reduce", locale="es-MX"
        )
        pagina = contexto.new_page()
        pagina.set_default_timeout(20_000)

        def paso(nombre: str) -> None:
            pasos[nombre] = _aviso(pagina)
            pagina.screenshot(path=str(carpeta / f"{nombre}.png"))

        # Paso 0, antes de subir al escenario: las zonas ya están marcadas.
        zonas = nodo_local.ProveedorSintetico("sano").video().verdad["zonas"]
        assert api.put("/api/nodo/zonas", json=zonas).status_code == 200

        # Paso 1: centro de mando, todo en gris «Sin línea base».
        pagina.goto(f"{servidor}/#/mapa")
        expect(pagina.get_by_text("Sin línea base").first).to_be_visible()
        visto["colores_al_abrir"] = {e["estado"]["color"] for e in api.get("/api/edificios").json()}
        paso("1-centro-de-mando-sin-linea-base")

        # Paso 2: tomar el pulso y guardarlo como línea base → verde.
        pagina.goto(f"{servidor}/#/medicion")
        _tomar_pulso(pagina)
        pagina.get_by_role("button", name="Guardar como línea base").click()
        expect(pagina.get_by_role("button", name="Guardada como línea base")).to_be_visible()
        paso("2-linea-base-tomada")
        pagina.get_by_role("button", name="Ver en el mapa").click()
        expect(pagina.get_by_text("Sin cambio medible").first).to_be_visible()
        torre = next(e for e in api.get("/api/edificios").json() if e["nombre"] == TORRE)
        visto["tras_linea_base"] = torre["estado"]
        paso("2-centro-de-mando-en-verde")

        # Paso 3: registrar el sismo → pendiente; medir la torre dañada → cambia de color.
        pagina.get_by_role("button", name="Registrar sismo").click()
        inicio = time.monotonic()
        # «Cerrar sismo» y la lista de pendientes solo existen con el evento ya abierto.
        expect(pagina.get_by_role("button", name="Cerrar sismo")).to_be_visible()
        expect(pagina.get_by_role("list", name="Sin medir después del sismo").get_by_text(TORRE)).to_be_visible()
        visto["tras_sismo"] = api.get(f"/api/edificios/{torre['id']}").json()["estado"]
        paso("3-sismo-registrado-pendiente")
        nodo_local.reiniciar(nodo_local.ProveedorSintetico("rojo"))
        pagina.get_by_role("button", name="Tomar pulso", exact=True).click()
        _tomar_pulso(pagina)
        # Paso 5 (misma medición): la curva cruda y la compensada, en el resultado.
        expect(pagina.get_by_text("Espectro de vibración")).to_be_visible()
        paso("5-medicion-tras-el-sismo-cruda-y-compensada")
        pagina.get_by_role("button", name="Ver en el mapa").click()
        orden = pagina.get_by_role("list", name="Orden de inspección")
        expect(orden.get_by_text("Revisar primero")).to_be_visible()
        visto["segundos_sismo_a_color"] = time.monotonic() - inicio
        visto["primero_en_la_lista"] = orden.get_by_role("listitem").first.inner_text()
        visto["final"] = api.get(f"/api/edificios/{torre['id']}").json()
        paso("3-centro-de-mando-tras-medir")

        # Paso 4: informe para Protección Civil.
        evento = api.get("/api/eventos/abierto").json()
        pagina.goto(f"{servidor}/#/informe/{evento['id']}")
        pagina.get_by_role("button", name="Generar informe").click()
        aviso_informe = pagina.get_by_role("note", name="Aviso de tamizaje del informe")
        expect(aviso_informe).to_be_visible()
        visto["informe_texto"] = pagina.locator("#contenido").inner_text()
        visto["informe_aviso"] = aviso_informe.inner_text()
        visto["informe_api"] = api.get(f"/api/eventos/{evento['id']}/informe").json()
        paso("4-informe")

        contexto.close()
        navegador.close()
    api.close()

    if carpeta == CAPTURAS:
        f = visto["final"]["estado"]
        (CAPTURAS / "tiempos.md").write_text(
            "# Tiempos del recorrido de la demo\n\n"
            "Medidos por `e2e/test_demo_navegador.py` (Playwright, 1280×720, movimiento reducido) "
            "con el nodo local alimentado por los videos sintéticos de las pruebas, que no esperan "
            "los 20 s de una medición en vivo. No son tiempos de la torre real: esos son «no medido» "
            "hasta el ensayo.\n\n"
            "| Tramo | Segundos |\n|---|---:|\n"
            f"| De pulsar «Registrar sismo» a ver «{f['texto']}» en la lista del mapa | "
            f"{visto['segundos_sismo_a_color']:.1f} |\n",
            encoding="utf-8",
        )
    return visto


def test_el_recorrido_completo_termina_en_rojo_con_informe(recorrido):
    assert recorrido["colores_al_abrir"] == {"gris"}
    assert recorrido["tras_linea_base"]["color"] == "verde"
    assert recorrido["tras_sismo"]["texto"] == "Pendiente de medir tras el sismo"

    final = recorrido["final"]
    assert final["estado"]["color"] == "rojo"
    assert final["estado"]["prioridad"] == 1
    assert [m["aceptada"] for m in final["mediciones"]] == [True, True]
    # Los videos sintéticos van rotulados: nunca pasan por medición real.
    assert all(m["origen"] == "sintetico" and m["demo_data"] for m in final["mediciones"])
    assert TORRE in recorrido["primero_en_la_lista"]
    assert "Revisar primero" in recorrido["primero_en_la_lista"]
    # El wow cabe en el tiempo de la demo (sprint: 90 s).
    assert recorrido["segundos_sismo_a_color"] < 90

    informe = recorrido["informe_api"]
    assert informe["redaccion"] == "plantilla" and informe["demo_data"] is True
    assert informe["orden"][0]["nombre"] == TORRE
    assert TORRE in recorrido["informe_texto"]
    assert "No certifica" in recorrido["informe_aviso"]


def test_el_aviso_de_tamizaje_esta_visible_en_cada_paso(recorrido):
    pasos = recorrido["pasos"]
    assert len(pasos) == 7
    for nombre, aviso in pasos.items():
        caja = aviso["caja"]
        assert caja is not None, nombre
        assert "Tamizaje para priorizar inspecciones" in aviso["texto"], nombre
        assert "No certifica" in aviso["texto"], nombre
        # Dentro del cuadro de 1280×720, sin desplazarse.
        assert caja["x"] >= 0 and caja["y"] >= 0, nombre
        assert caja["x"] + caja["width"] <= ANCHO, nombre
        assert caja["y"] + caja["height"] <= ALTO, nombre
        assert (recorrido["carpeta"] / f"{nombre}.png").stat().st_size > 10_000, nombre
