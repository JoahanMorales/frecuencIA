"""Simulacro de ciudad: edificios ficticios y rotulados para mostrar la priorización a escala.

Apagado por defecto. Encendido, carga los 40 edificios de `app/datos/simulacro.json`
(nombres genéricos, sin dirección, coordenadas con tres decimales: puntos esquemáticos
que el equipo no ha cotejado contra inmuebles reales) y a cada uno le da una línea base y
una medición posterior, ambas `origen: sintetico` y `demo_data: true`, con semilla fija.
Las maquetas reales nunca se tocan.
"""

import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.services import almacen

DATOS = Path(__file__).resolve().parent.parent / "datos" / "simulacro.json"
SEMILLA = 2026
# Cuántos quedan en cada color al encender (el resto, hasta 40, queda en verde): la mayoría en verde.
AMARILLOS = 7
ROJOS = 4


def cuantos() -> int:
    """Cuántos edificios del simulacro hay cargados ahora."""
    return sum(1 for e in almacen.listar_edificios() if e["demo_data"])


def _medicion(edificio_id: str, f0_hz: float, momento: datetime) -> dict:
    incertidumbre = max(0.02, round(0.008 * f0_hz, 3))
    return {
        "edificio_id": edificio_id,
        "tomada_en": momento.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "origen": "sintetico",
        "demo_data": True,
        "fps_real": 30.0,
        "jitter_ms": 2.5,
        "duracion_s": 20.0,
        "golpes_validos": 5,
        "f0_hz": round(f0_hz, 3),
        "incertidumbre_hz": incertidumbre,
        "calidad": 0.9,
        "aceptada": True,
        "motivo_rechazo": None,
        "f0_cruda_hz": None,
        "por_piso": [],
        "espectro": None,
    }


def encender() -> int:
    """Carga el simulacro (sin duplicar si ya está encendido) y devuelve cuántos edificios hay."""
    if cuantos():
        return cuantos()
    fuente = json.loads(DATOS.read_text(encoding="utf-8"))
    rng = random.Random(SEMILLA)
    destinos = (
        ["amarillo"] * AMARILLOS
        + ["rojo"] * ROJOS
        + ["verde"] * (len(fuente) - AMARILLOS - ROJOS)
    )
    rng.shuffle(destinos)
    ahora = datetime.now(UTC)
    for datos, destino in zip(fuente, destinos, strict=True):
        edificio = almacen.crear_edificio(
            {**datos, "es_maqueta": False, "demo_data": True}
        )
        # Regla empírica (IDEA.md §10): periodo ≈ 0.1 s por piso, es decir, f ≈ 10 / pisos Hz.
        f_base = 10.0 / datos["pisos"] * rng.uniform(0.92, 1.08)
        caida = {
            "verde": rng.uniform(0.0, 3.5),
            "amarillo": rng.uniform(6.0, 11.0),
            "rojo": rng.uniform(22.0, 32.0),
        }[destino]
        base = almacen.guardar_medicion(
            _medicion(edificio["id"], f_base, ahora - timedelta(hours=1))
        )
        almacen.fijar_linea_base(edificio["id"], base["id"])
        almacen.guardar_medicion(
            _medicion(edificio["id"], f_base * (1 - caida / 100), ahora)
        )
    return cuantos()


def apagar() -> int:
    """Quita todos los edificios del simulacro con sus mediciones y referencias. Las maquetas no se tocan."""
    with almacen._bd() as bd:
        ids = "SELECT id FROM edificios WHERE demo_data = 1 AND es_maqueta = 0"
        bd.execute(f"DELETE FROM mediciones WHERE edificio_id IN ({ids})")
        bd.execute(f"DELETE FROM referencias WHERE edificio_id IN ({ids})")
        bd.execute("DELETE FROM edificios WHERE demo_data = 1 AND es_maqueta = 0")
    return cuantos()
