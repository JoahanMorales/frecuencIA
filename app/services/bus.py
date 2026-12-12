"""Bus en memoria para el tiempo real: quien guarda publica y `GET /api/stream` escucha.

Seguro entre hilos: el nodo local publica desde su hilo de medición y las rutas desde
los del servidor. Cada suscriptor tiene su propia cola de pares `(tipo, datos)`, con
`tipo` uno de los eventos del contrato (`medicion`, `estado`, `evento`, `nodo_progreso`)
y `datos` listo para JSON.
"""

import queue
import threading

# Un suscriptor que dejó de leer no crece sin límite: al llenarse pierde los avisos nuevos.
AVISOS_MAXIMOS = 1000

_candado = threading.Lock()
_suscriptores: list[queue.Queue] = []


def suscribir() -> queue.Queue:
    """Devuelve una cola que recibe todo lo que se publique hasta `cancelar(cola)`."""
    cola: queue.Queue = queue.Queue(maxsize=AVISOS_MAXIMOS)
    with _candado:
        _suscriptores.append(cola)
    return cola


def cancelar(cola: queue.Queue) -> None:
    with _candado:
        if cola in _suscriptores:
            _suscriptores.remove(cola)


def publicar(tipo: str, datos: dict) -> None:
    with _candado:
        suscriptores = list(_suscriptores)
    for cola in suscriptores:
        try:
            cola.put_nowait((tipo, datos))
        except queue.Full:
            pass
