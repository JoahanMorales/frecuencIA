"""Mesa sísmica de la demo: el servidor reenvía las órdenes al servidor de la mesa (docs/mesa.md).

La mesa es un servidor aparte (una Jetson con un Arduino) que tiene su propia página. Aquí solo
se reenvía: no hay estado simulado. Si la mesa no está configurada o no responde, se dice.
La clave (`MESA_TOKEN`) viaja a la mesa en un encabezado y nunca sale en una respuesta.
"""

import httpx
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.config import RAIZ

ESPERA_S = 3.0
ESCENARIOS = ("replicas", "premonitor", "cercano", "lejano")
SIN_CONFIGURAR = "La mesa no está configurada: falta MESA_URL en .env."
NO_RESPONDE = "La mesa no responde: revise que esté encendida y en la misma red."

# Las pruebas cambian estos dos: el archivo .env que se lee y el transporte de httpx.
ARCHIVO_ENV = RAIZ / ".env"
transporte = None


class MesaNoDisponible(Exception):
    """La orden no llegó a la mesa o la mesa la rechazó; el texto es el motivo, sin secretos."""


class _Config(BaseSettings):
    model_config = SettingsConfigDict(env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True)

    mesa_url: str = ""
    mesa_token: str = ""


def _config() -> _Config:
    return _Config(_env_file=ARCHIVO_ENV)


def _pedir(metodo: str, ruta: str, cuerpo: dict | None = None) -> httpx.Response:
    config = _config()
    if not config.mesa_url:
        raise MesaNoDisponible(SIN_CONFIGURAR)
    encabezados = {"X-Token": config.mesa_token} if config.mesa_token else {}
    try:
        with httpx.Client(base_url=config.mesa_url, timeout=ESPERA_S, transport=transporte) as cliente:
            return cliente.request(metodo, ruta, json=cuerpo, headers=encabezados)
    except (httpx.TransportError, httpx.InvalidURL) as error:
        raise MesaNoDisponible(NO_RESPONDE) from error


def _json(respuesta: httpx.Response) -> dict:
    try:
        datos = respuesta.json()
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


def _apagada(motivo: str) -> dict:
    return {
        "disponible": False, "motivo": motivo, "arduino_conectado": False, "temblando": False,
        "intensidad": None, "segundos": None, "transcurrido_s": None, "fuerza_pct": None, "motor_pct": None,
        "escenario": None, "fase": None, "fases": None,
    }


def estado() -> dict:
    """Lo que la mesa dice de sí misma, con nombres propios; `disponible: false` lleva su motivo."""
    try:
        respuesta = _pedir("GET", "/api/estado")
    except MesaNoDisponible as error:
        return _apagada(str(error))
    datos = _json(respuesta)
    if respuesta.status_code != 200 or "conectado" not in datos:
        return _apagada(f"La mesa respondió {respuesta.status_code} al pedirle su estado.")
    temblando = bool(datos.get("moviendo"))
    fases = int(datos.get("fases") or 0)
    return {
        "disponible": True,
        "motivo": None,
        "arduino_conectado": bool(datos["conectado"]),
        "temblando": temblando,
        "intensidad": int(datos.get("intensidad") or 0) or None,
        "segundos": int(datos.get("segundos") or 0) or None,
        "transcurrido_s": round(int(datos.get("ms") or 0) / 1000, 1) if temblando else None,
        "fuerza_pct": int(datos.get("fuerza") or 0) if temblando else None,
        "motor_pct": int(datos.get("motor") or 0) if temblando else None,
        "escenario": (str(datos.get("escenario") or "") or None) if fases else None,
        "fase": int(datos.get("fase") or 0) if fases else None,
        "fases": fases or None,
    }


def ordenar(ruta: str, cuerpo: dict | None = None) -> dict:
    """Manda una orden a la mesa. Lanza MesaNoDisponible con el motivo si no se cumplió."""
    respuesta = _pedir("POST", ruta, cuerpo or {})
    datos = _json(respuesta)
    if respuesta.status_code == 200 and datos.get("ok"):
        return {"ok": True}
    if respuesta.status_code == 401:
        raise MesaNoDisponible("La mesa rechazó la clave: revise MESA_TOKEN en .env.")
    if respuesta.status_code == 404:
        raise MesaNoDisponible("El servidor de la mesa no tiene escenarios: hay que actualizarlo.")
    error = datos.get("error")
    detalle = f"«{error}»" if isinstance(error, str) and error else f"el código {respuesta.status_code}"
    raise MesaNoDisponible(f"La mesa no cumplió la orden: respondió {detalle}.")
