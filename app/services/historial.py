"""Historial de un edificio: todas sus pruebas y la caída acumulada (docs/historial.md).

Compone lecturas que el almacén ya ofrece y deja toda regla al semáforo: cada caída y
cada incertidumbre relativa salen de `semaforo.clasificar`, con su mismo redondeo. Es
tamizaje: una frecuencia que sube lleva la nota del semáforo, nunca se presenta como
una mejora del edificio.
"""

import math
from datetime import UTC, datetime

from app.services import almacen, semaforo


def _momento(texto: str) -> datetime:
    return datetime.fromisoformat(texto)


def _texto_utc(momento: datetime | None) -> str | None:
    if momento is None:
        return None
    return momento.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _dentro(momento: datetime, desde: datetime | None, hasta: datetime | None) -> bool:
    return (desde is None or momento >= desde) and (hasta is None or momento <= hasta)


def _caida(
    referencia: dict | None, medicion: dict
) -> tuple[float | None, float | None]:
    """Caída de `medicion` contra `referencia` y su incertidumbre, en %, como las da el semáforo."""
    if referencia is None:
        return None, None
    estado = semaforo.clasificar(
        referencia["f0_hz"],
        referencia["incertidumbre_hz"],
        medicion["f0_hz"],
        medicion["incertidumbre_hz"],
    )
    return estado["caida_pct"], estado["u_pct"]


def _estados(mediciones: list[dict], base: dict | None) -> dict[str, dict]:
    """El semáforo del edificio justo después de cada medición, contra su línea base.

    Sigue la regla del almacén: una medición recibida con un evento abierto solo se
    compara con las aceptadas de ese evento (si no hay ninguna, queda pendiente); fuera
    de un evento cuenta la última aceptada hasta ese momento. Una rechazada no cambia nada.
    """
    estados = {}
    ultima = None
    ultima_por_evento: dict[str, dict] = {}
    for medicion in mediciones:
        evento_id = medicion.get("evento_id")
        if medicion["aceptada"]:
            ultima = medicion
            if evento_id is not None:
                ultima_por_evento[evento_id] = medicion
        actual = None
        if base is not None:
            actual = (
                ultima_por_evento.get(evento_id) if evento_id is not None else ultima
            )
        estado = semaforo.clasificar(
            base and base["f0_hz"],
            base and base["incertidumbre_hz"],
            actual and actual["f0_hz"],
            actual and actual["incertidumbre_hz"],
            pendiente_tras_sismo=evento_id is not None and actual is None,
        )
        estados[medicion["id"]] = {
            **estado,
            "calculado_con": {
                "linea_base_id": base and base["id"],
                "medicion_id": actual and actual["id"],
            },
        }
    return estados


def _extremo(medicion: dict) -> dict:
    return {
        "medicion_id": medicion["id"],
        "tomada_en": medicion["tomada_en"],
        "f0_hz": medicion["f0_hz"],
        "incertidumbre_hz": medicion["incertidumbre_hz"],
    }


def _resumen(
    serie: list[dict], aceptadas: list[dict], eventos: list[dict]
) -> dict | None:
    if not serie:
        return None
    resumen = {
        "primera": None,
        "ultima": None,
        "caida_total_pct": None,
        "u_caida_total_pct": None,
        "caida_total_hz": None,
        "incertidumbre_caida_total_hz": None,
        "aceptadas": len(aceptadas),
        "rechazadas": len(serie) - len(aceptadas),
        "eventos_en_medio": 0,
        "nota": None,
    }
    if not aceptadas:
        return resumen
    primera, ultima = aceptadas[0], aceptadas[-1]
    resumen["primera"], resumen["ultima"] = _extremo(primera), _extremo(ultima)
    if len(aceptadas) < 2:
        return resumen  # con una sola prueba aceptada no hay caída que medir
    caida_pct, u_pct = _caida(primera, ultima)
    inicio, fin = _momento(primera["tomada_en"]), _momento(ultima["tomada_en"])
    resumen.update(
        caida_total_pct=caida_pct,
        u_caida_total_pct=u_pct,
        caida_total_hz=round(primera["f0_hz"] - ultima["f0_hz"], 3) + 0.0,
        incertidumbre_caida_total_hz=round(
            math.hypot(primera["incertidumbre_hz"], ultima["incertidumbre_hz"]), 3
        ),
        eventos_en_medio=sum(
            1 for e in eventos if inicio < _momento(e["iniciado_en"]) <= fin
        ),
    )
    # La nota y su umbral son los del semáforo; aquí se aplica también cuando el semáforo
    # no llega a su regla 6 (incertidumbre alta), para que una subida nunca quede sin aviso.
    if caida_pct is not None and caida_pct < -semaforo.UMBRAL_SUBIDA_PCT:
        resumen["nota"] = semaforo.NOTA_FRECUENCIA_SUBIO
    return resumen


def construir(
    edificio_id: str, desde: datetime | None = None, hasta: datetime | None = None
) -> dict | None:
    """El historial del edificio dentro de la ventana `[desde, hasta]`. None si el edificio no existe."""
    edificio = almacen.obtener_edificio(edificio_id)
    if edificio is None:
        return None
    todas = sorted(
        almacen.mediciones_de(edificio_id), key=lambda m: _momento(m["tomada_en"])
    )
    base = (
        almacen.obtener_medicion(edificio["linea_base_id"])
        if edificio["linea_base_id"]
        else None
    )
    estados = _estados(
        todas, base
    )  # con toda la historia: el estado no depende de la ventana
    eventos = sorted(almacen.listar_eventos(), key=lambda e: _momento(e["iniciado_en"]))

    serie, aceptadas = [], []
    for medicion in todas:
        if not _dentro(_momento(medicion["tomada_en"]), desde, hasta):
            continue
        desde_inicio = desde_anterior = (None, None)
        if medicion["aceptada"]:
            if aceptadas:
                desde_inicio = _caida(aceptadas[0], medicion)
                desde_anterior = _caida(aceptadas[-1], medicion)
            else:
                # La primera aceptada es el inicio: su caída contra sí misma se calcula (0.0),
                # pero no hay incertidumbre de comparar una medición consigo misma.
                desde_inicio = (_caida(medicion, medicion)[0], None)
            aceptadas.append(medicion)
        serie.append(
            {
                "medicion_id": medicion["id"],
                "tomada_en": medicion["tomada_en"],
                "origen": medicion["origen"],
                "demo_data": bool(medicion.get("demo_data", False)),
                "f0_hz": medicion.get("f0_hz"),
                "incertidumbre_hz": medicion.get("incertidumbre_hz"),
                "aceptada": bool(medicion["aceptada"]),
                "motivo_rechazo": medicion.get("motivo_rechazo"),
                "evento_id": medicion.get("evento_id"),
                "caida_desde_inicio_pct": desde_inicio[0],
                "u_desde_inicio_pct": desde_inicio[1],
                "caida_desde_anterior_pct": desde_anterior[0],
                "u_desde_anterior_pct": desde_anterior[1],
                "estado": estados[medicion["id"]],
            }
        )
    return {
        "edificio_id": edificio_id,
        "desde": _texto_utc(desde),
        "hasta": _texto_utc(hasta),
        "linea_base_id": base and base["id"],
        "demo_data": any(m["demo_data"] for m in serie),
        "serie": serie,
        "eventos": [
            e for e in eventos if _dentro(_momento(e["iniciado_en"]), desde, hasta)
        ],
        "resumen": _resumen(serie, aceptadas, eventos),
    }
