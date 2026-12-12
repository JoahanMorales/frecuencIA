"""Fixtures de la prueba de punta a punta: la app real en un hilo, con una base temporal."""

import socket
import threading
import time

import httpx
import pytest
import uvicorn

from app.config import obtener_config
from app.main import app
from app.services import redaccion
from pulso.sintetico import escribir_video, generar, parametros_caso
from pulso.zonas import guardar


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class AppViva:
    """La API real corriendo; las pruebas le hablan por HTTP, igual que un nodo de campo."""

    def __init__(self, url: str, carpeta):
        self.url = url
        self.carpeta = carpeta
        self.http = httpx.Client(base_url=url, timeout=20.0)

    def edificios(self) -> list[dict]:
        return self.http.get("/api/edificios").json()

    def edificio(self, edificio_id: str) -> dict:
        r = self.http.get(f"/api/edificios/{edificio_id}")
        assert r.status_code == 200, r.text
        return r.json()

    def estado(self, edificio_id: str) -> dict:
        return self.edificio(edificio_id)["estado"]

    def abrir_evento(self, nombre: str = "Sismo de prueba") -> dict:
        r = self.http.post("/api/eventos", json={"nombre": nombre})
        assert r.status_code == 201, r.text
        return r.json()

    def nodo(self, edificio_id: str, video, *extra) -> int:
        """Corre `python -m pulso.nodo` (su `main`) contra esta API con un video de archivo."""
        from pulso import nodo

        return nodo.main(
            [
                "--edificio",
                edificio_id,
                "--archivo",
                str(video),
                "--api",
                self.url,
                "--pendientes",
                str(self.carpeta / "pendientes"),
                *extra,
            ]
        )


@pytest.fixture
def app_viva(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pulso.sqlite3"))
    monkeypatch.setenv(
        "DEMO_MODE", "true"
    )  # el informe sale de la plantilla, sin red ni llave
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(redaccion, "ARCHIVO_ENV", tmp_path / "no-existe.env")
    obtener_config.cache_clear()
    puerto = _puerto_libre()
    servidor = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="warning")
    )
    hilo = threading.Thread(target=servidor.run, daemon=True)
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
        servidor.should_exit = True
        raise RuntimeError("la app no arrancó en 15 s")
    viva = AppViva(url, tmp_path)
    yield viva
    viva.http.close()
    servidor.should_exit = True
    hilo.join(timeout=10)
    obtener_config.cache_clear()


@pytest.fixture(scope="module")
def videos(tmp_path_factory):
    """Videos sintéticos escritos a disco con su CSV de tiempos y sus zonas, una sola vez."""
    carpeta = tmp_path_factory.mktemp("videos")
    casos = {
        "sano": parametros_caso("sano", modo_camara="aleatorio", semilla=51),
        "danado": parametros_caso("rojo", modo_camara="aleatorio", semilla=52),
        "amarillo": parametros_caso("amarillo", modo_camara="aleatorio", semilla=53),
        # La cámara se mueve (1.3 Hz, 4 px) más de lo que se mueve el edificio (≤ 1.5 px).
        "camara_movil": parametros_caso("sano", modo_camara="senoidal", semilla=54),
        # Un solo golpe: la medición se rechaza.
        "un_golpe": parametros_caso(
            "sano", golpes_s=(5.0,), fraccion_perdidos=0.0, semilla=55
        ),
    }
    rutas = {}
    for nombre, parametros in casos.items():
        video = generar(parametros)
        ruta, _ = escribir_video(video, carpeta / f"{nombre}.mp4")
        guardar(video.verdad["zonas"], carpeta / f"{nombre}.zonas.json")
        rutas[nombre] = ruta
    return rutas
