"""Almacén SQLite de la aplicación: edificios, mediciones, eventos, referencias e informes.

Un solo archivo (`RUTA_BD`) y la biblioteca estándar. Todas las tablas del contrato se
crean aquí, para que ninguna otra tarea toque el esquema. Las funciones reciben y
devuelven diccionarios listos para JSON, con la forma de `app/schemas/` (los tiempos como
texto ISO 8601 en UTC). Cada llamada abre y cierra su conexión: sirve desde cualquier hilo.

El Estado de un edificio no se guarda: `edificios_con_estado` lo calcula al leer con
`semaforo.clasificar`.
"""

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from app.config import obtener_config
from app.services import semaforo

MAQUETAS = Path(__file__).resolve().parent.parent / "datos" / "edificios.json"

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS edificios (
    orden INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    tipo_uso TEXT NOT NULL,
    pisos INTEGER NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    es_maqueta INTEGER NOT NULL,
    demo_data INTEGER NOT NULL,
    linea_base_id TEXT
);
CREATE TABLE IF NOT EXISTS mediciones (
    orden INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    edificio_id TEXT NOT NULL,
    evento_id TEXT,
    tomada_en TEXT NOT NULL,
    aceptada INTEGER NOT NULL,
    datos TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS mediciones_por_edificio ON mediciones (edificio_id, orden);
CREATE TABLE IF NOT EXISTS eventos (
    orden INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    iniciado_en TEXT NOT NULL,
    cerrado_en TEXT
);
CREATE TABLE IF NOT EXISTS referencias (
    orden INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    edificio_id TEXT NOT NULL,
    tomada_en TEXT NOT NULL,
    datos TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS informes (
    orden INTEGER PRIMARY KEY AUTOINCREMENT,
    evento_id TEXT NOT NULL,
    datos TEXT NOT NULL
);
"""

_candado = threading.Lock()
_preparadas: set[Path] = set()


class EventoYaAbierto(ValueError):
    """Solo puede haber un evento sísmico abierto a la vez."""


def ahora() -> str:
    """El momento actual como lo escribe el contrato: ISO 8601 en UTC con sufijo Z."""
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _id(prefijo: str) -> str:
    return f"{prefijo}-{uuid.uuid4().hex[:12]}"


def _preparar(ruta: Path) -> None:
    """Crea las tablas y, con la base vacía, carga las maquetas de `app/datos/edificios.json`."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    bd = sqlite3.connect(ruta, timeout=10)
    try:
        with bd:
            bd.executescript(_ESQUEMA)
            if bd.execute("SELECT COUNT(*) FROM edificios").fetchone()[0] == 0:
                for maqueta in json.loads(MAQUETAS.read_text(encoding="utf-8")):
                    _insertar_edificio(bd, maqueta)
    finally:
        bd.close()


@contextmanager
def _bd():
    ruta = obtener_config().ruta_bd_absoluta
    with _candado:
        # Un archivo borrado (pruebas, reinicio de la demo) se vuelve a preparar.
        if ruta not in _preparadas or not ruta.exists():
            _preparar(ruta)
            _preparadas.add(ruta)
    bd = sqlite3.connect(ruta, timeout=10)
    bd.row_factory = sqlite3.Row
    try:
        with bd:
            yield bd
    finally:
        bd.close()


# --- Edificios ---


def _insertar_edificio(bd, datos: dict) -> str:
    edificio_id = datos.get("id") or _id("edi")
    bd.execute(
        "INSERT INTO edificios (id, nombre, tipo_uso, pisos, lat, lon, es_maqueta, demo_data)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            edificio_id,
            datos["nombre"],
            datos["tipo_uso"],
            datos["pisos"],
            datos["lat"],
            datos["lon"],
            int(bool(datos.get("es_maqueta", False))),
            int(bool(datos.get("demo_data", False))),
        ),
    )
    return edificio_id


def _edificio(fila) -> dict:
    edificio = {campo: fila[campo] for campo in ("id", "nombre", "tipo_uso", "pisos", "lat", "lon", "linea_base_id")}
    edificio["es_maqueta"] = bool(fila["es_maqueta"])
    edificio["demo_data"] = bool(fila["demo_data"])
    return edificio


def crear_edificio(datos: dict) -> dict:
    """Guarda un `EdificioNuevo` y devuelve el edificio con su `id`, sin estado."""
    with _bd() as bd:
        edificio_id = _insertar_edificio(bd, datos)
    return obtener_edificio(edificio_id)


def obtener_edificio(edificio_id: str) -> dict | None:
    with _bd() as bd:
        fila = bd.execute("SELECT * FROM edificios WHERE id = ?", (edificio_id,)).fetchone()
    return _edificio(fila) if fila else None


def listar_edificios() -> list[dict]:
    """Todos los edificios, sin estado, en el orden en que se crearon."""
    with _bd() as bd:
        filas = bd.execute("SELECT * FROM edificios ORDER BY orden").fetchall()
    return [_edificio(fila) for fila in filas]


def fijar_linea_base(edificio_id: str, medicion_id: str) -> None:
    with _bd() as bd:
        bd.execute("UPDATE edificios SET linea_base_id = ? WHERE id = ?", (medicion_id, edificio_id))


# --- Mediciones ---


def guardar_medicion(datos: dict) -> dict:
    """Guarda una `MedicionEntrada`. Asigna `id` y `evento_id` (el evento abierto, o None)."""
    with _bd() as bd:
        abierto = bd.execute("SELECT id FROM eventos WHERE cerrado_en IS NULL").fetchone()
        medicion = {**datos, "id": _id("med"), "evento_id": abierto["id"] if abierto else None}
        bd.execute(
            "INSERT INTO mediciones (id, edificio_id, evento_id, tomada_en, aceptada, datos)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                medicion["id"],
                medicion["edificio_id"],
                medicion["evento_id"],
                medicion["tomada_en"],
                int(bool(medicion["aceptada"])),
                json.dumps(medicion, ensure_ascii=False),
            ),
        )
    return medicion


def obtener_medicion(medicion_id: str) -> dict | None:
    with _bd() as bd:
        fila = bd.execute("SELECT datos FROM mediciones WHERE id = ?", (medicion_id,)).fetchone()
    return json.loads(fila["datos"]) if fila else None


def mediciones_de(edificio_id: str) -> list[dict]:
    """El historial del edificio, aceptadas y rechazadas, de la más antigua a la más reciente."""
    with _bd() as bd:
        filas = bd.execute(
            "SELECT datos FROM mediciones WHERE edificio_id = ? ORDER BY tomada_en, orden", (edificio_id,)
        ).fetchall()
    return [json.loads(fila["datos"]) for fila in filas]


def ultima_aceptada(edificio_id: str, evento_id: str | None = None, desde_id: str | None = None) -> dict | None:
    """La última medición aceptada que recibió el servidor para el edificio.

    Con `evento_id`, solo las recibidas dentro de ese evento. Con `desde_id`, solo esa
    medición y las recibidas después de ella. None si no hay ninguna.
    """
    consulta = "SELECT datos FROM mediciones WHERE edificio_id = ? AND aceptada = 1"
    valores: list = [edificio_id]
    if evento_id is not None:
        consulta += " AND evento_id = ?"
        valores.append(evento_id)
    if desde_id is not None:
        consulta += " AND orden >= (SELECT orden FROM mediciones WHERE id = ?)"
        valores.append(desde_id)
    with _bd() as bd:
        fila = bd.execute(consulta + " ORDER BY orden DESC LIMIT 1", valores).fetchone()
    return json.loads(fila["datos"]) if fila else None


# --- Eventos sísmicos ---


def _evento(fila) -> dict:
    return {campo: fila[campo] for campo in ("id", "nombre", "iniciado_en", "cerrado_en")}


def crear_evento(nombre: str) -> dict:
    """Abre un evento. Lanza `EventoYaAbierto` si ya hay uno abierto."""
    evento = {"id": _id("evt"), "nombre": nombre, "iniciado_en": ahora(), "cerrado_en": None}
    with _bd() as bd:
        if bd.execute("SELECT 1 FROM eventos WHERE cerrado_en IS NULL").fetchone():
            raise EventoYaAbierto("Ya hay un evento sísmico abierto.")
        bd.execute(
            "INSERT INTO eventos (id, nombre, iniciado_en) VALUES (?, ?, ?)",
            (evento["id"], evento["nombre"], evento["iniciado_en"]),
        )
    return evento


def evento_abierto() -> dict | None:
    with _bd() as bd:
        fila = bd.execute("SELECT * FROM eventos WHERE cerrado_en IS NULL").fetchone()
    return _evento(fila) if fila else None


def obtener_evento(evento_id: str) -> dict | None:
    with _bd() as bd:
        fila = bd.execute("SELECT * FROM eventos WHERE id = ?", (evento_id,)).fetchone()
    return _evento(fila) if fila else None


def listar_eventos() -> list[dict]:
    """Todos los eventos, del más reciente al más antiguo."""
    with _bd() as bd:
        filas = bd.execute("SELECT * FROM eventos ORDER BY orden DESC").fetchall()
    return [_evento(fila) for fila in filas]


def cerrar_evento(evento_id: str) -> dict | None:
    """Cierra el evento si está abierto y lo devuelve como quedó. None si no existe."""
    with _bd() as bd:
        bd.execute(
            "UPDATE eventos SET cerrado_en = ? WHERE id = ? AND cerrado_en IS NULL", (ahora(), evento_id)
        )
    return obtener_evento(evento_id)


# --- Referencias ---


def guardar_referencia(datos: dict) -> dict:
    """Guarda una Referencia (`edificio_id`, `instrumento`, `f0_hz`, `tomada_en`, `medicion_id`) y le asigna `id`."""
    referencia = {**datos, "id": _id("ref")}
    with _bd() as bd:
        bd.execute(
            "INSERT INTO referencias (id, edificio_id, tomada_en, datos) VALUES (?, ?, ?, ?)",
            (
                referencia["id"],
                referencia["edificio_id"],
                referencia["tomada_en"],
                json.dumps(referencia, ensure_ascii=False),
            ),
        )
    return referencia


def referencias_de(edificio_id: str) -> list[dict]:
    """Las referencias del edificio, de la más reciente a la más antigua."""
    with _bd() as bd:
        filas = bd.execute(
            "SELECT datos FROM referencias WHERE edificio_id = ? ORDER BY tomada_en DESC, orden DESC",
            (edificio_id,),
        ).fetchall()
    return [json.loads(fila["datos"]) for fila in filas]


# --- Informes ---


def guardar_informe(datos: dict) -> dict:
    """Guarda un Informe completo (lleva su `evento_id`)."""
    with _bd() as bd:
        bd.execute(
            "INSERT INTO informes (evento_id, datos) VALUES (?, ?)",
            (datos["evento_id"], json.dumps(datos, ensure_ascii=False)),
        )
    return datos


def ultimo_informe(evento_id: str) -> dict | None:
    with _bd() as bd:
        fila = bd.execute(
            "SELECT datos FROM informes WHERE evento_id = ? ORDER BY orden DESC LIMIT 1", (evento_id,)
        ).fetchone()
    return json.loads(fila["datos"]) if fila else None


# --- Estado (derivado, nunca se guarda) ---


def _estado(edificio: dict, abierto: dict | None) -> dict:
    """El Estado del edificio, sin `prioridad` (esa sale de comparar todos los edificios)."""
    base = obtener_medicion(edificio["linea_base_id"]) if edificio["linea_base_id"] else None
    actual = None
    if base is not None:
        if abierto is not None:
            # Con un evento abierto solo cuentan las aceptadas recibidas dentro de él.
            actual = ultima_aceptada(edificio["id"], evento_id=abierto["id"])
        else:
            actual = ultima_aceptada(edificio["id"], desde_id=base["id"]) or base
    estado = semaforo.clasificar(
        base and base["f0_hz"],
        base and base["incertidumbre_hz"],
        actual and actual["f0_hz"],
        actual and actual["incertidumbre_hz"],
        pendiente_tras_sismo=abierto is not None and actual is None,
    )
    return {
        "edificio_id": edificio["id"],
        **estado,
        "prioridad": None,
        "calculado_con": {
            "linea_base_id": base and base["id"],
            "medicion_id": actual and actual["id"],
        },
    }


def edificios_con_estado(demo_data: bool | None = None) -> list[dict]:
    """Los edificios con su `estado` embebido y la `prioridad` del orden de inspección.

    La prioridad se calcula entre todos los edificios; `demo_data` solo filtra lo que se
    devuelve (True: los del simulacro; False: los que no lo son).
    """
    abierto = evento_abierto()
    edificios = [{**e, "estado": _estado(e, abierto)} for e in listar_edificios()]
    orden = semaforo.ordenar(
        [{"edificio_id": e["id"], "tipo_uso": e["tipo_uso"], **e["estado"]} for e in edificios]
    )
    prioridades = {renglon["edificio_id"]: renglon["prioridad"] for renglon in orden}
    for edificio in edificios:
        edificio["estado"]["prioridad"] = prioridades.get(edificio["id"])
    if demo_data is not None:
        edificios = [e for e in edificios if e["demo_data"] is demo_data]
    return edificios


def edificio_con_estado(edificio_id: str) -> dict | None:
    return next((e for e in edificios_con_estado() if e["id"] == edificio_id), None)
