"""Validación contra un instrumento aparte: la frecuencia de un CSV y la comparación con la cámara.

El servidor no lee ningún sensor: una persona captura la referencia (un valor o el CSV de
aceleración que exporta phyphox) y aquí solo se calcula su frecuencia y se compara.
"""

import csv
import io
from datetime import UTC, datetime

import numpy as np

from pulso import config
from pulso.espectro import estimar_f0, frecuencia_dominante

# Una medición por cámara cuenta como «cercana» a la referencia si está a esta distancia o menos.
VENTANA_COMPARACION_S = 10 * 60
_MUESTRAS_MINIMAS = 16
_ABSOLUTA = ("absolute", "absoluta", "total", "magnitude", "magnitud")


def _numero(texto: str) -> float:
    return float(texto.strip().strip('"').replace(",", "."))


def _leer_csv(texto: str) -> tuple[np.ndarray, np.ndarray]:
    """Devuelve (tiempos en s, series de aceleración: eje × muestra) o lanza ValueError con el motivo."""
    lineas = [linea for linea in texto.splitlines() if linea.strip()]
    if len(lineas) < 2:
        raise ValueError(
            "El CSV está vacío: necesita una fila de encabezados y las muestras."
        )
    cabecera = lineas[0]
    separador = max((";", "\t", ","), key=cabecera.count)
    if cabecera.count(separador) == 0:
        raise ValueError(
            "No se reconocen columnas en el CSV: sepárelas con coma, punto y coma o tabulador."
        )
    filas = list(csv.reader(lineas, delimiter=separador))
    nombres = [c.strip().lower() for c in filas[0]]
    tiempo = next(
        (i for i, n in enumerate(nombres) if "time" in n or "tiempo" in n), None
    )
    acel = [i for i, n in enumerate(nombres) if ("acc" in n or "acel" in n)]
    ejes = [i for i in acel if not any(p in nombres[i] for p in _ABSOLUTA)]
    if tiempo is None or not acel:
        raise ValueError(
            "No se reconocen columnas de tiempo y aceleración en el CSV: el encabezado debe decir "
            "«Time» o «Tiempo» y «Acceleration» o «Aceleración» (como lo exporta phyphox)."
        )
    if not ejes:
        raise ValueError(
            "El CSV solo trae la aceleración absoluta, que no sirve para medir una frecuencia: "
            "exporte también las columnas de los ejes (x, y, z)."
        )
    datos = []
    for fila in filas[1:]:
        try:
            datos.append([_numero(fila[tiempo])] + [_numero(fila[i]) for i in ejes])
        except (ValueError, IndexError):
            continue  # fila incompleta o con texto: se omite
    if len(datos) < _MUESTRAS_MINIMAS:
        raise ValueError(
            f"El CSV trae {len(datos)} muestras válidas y se necesitan al menos {_MUESTRAS_MINIMAS}."
        )
    matriz = np.array(datos, dtype=float)
    tiempos, series = matriz[:, 0], matriz[:, 1:].T
    if np.any(np.diff(tiempos) <= 0):
        raise ValueError(
            "Los tiempos del CSV deben ir en orden creciente, sin repetirse."
        )
    # Un eje que se mueve mucho menos que el principal (solo ruido) no aporta frecuencia: se descarta.
    desviaciones = series.std(axis=1)
    return tiempos, series[desviaciones >= 0.3 * desviaciones.max()]


def frecuencia_de_csv(texto: str) -> float:
    """Frecuencia natural (Hz) del CSV de aceleración, con el mismo método que la cámara.

    Lanza `ValueError` con el motivo si el CSV no tiene columnas reconocibles o no se
    encuentra una frecuencia.
    """
    tiempos, series = _leer_csv(texto)
    try:
        resultado = estimar_f0(series, tiempos)
        if resultado["suficiente"]:
            return round(float(resultado["f0_hz"]), 3)
        # Sin golpes bastantes (p. ej., una vibración continua) vale el pico dominante de la ventana.
        dominante = frecuencia_dominante(series, tiempos)
    except ValueError as error:
        raise ValueError(
            f"No se pudo calcular la frecuencia del CSV: {error}"
        ) from error
    if dominante is None:
        raise ValueError(
            f"No se encontró una frecuencia en el CSV: {resultado['motivo']} "
            f"(se piden al menos {config.GOLPES_MINIMOS} golpes claros)."
        )
    return round(float(dominante), 3)


def _instante(texto: str) -> datetime:
    return datetime.fromisoformat(texto.replace("Z", "+00:00")).astimezone(UTC)


def medicion_mas_cercana(mediciones: list[dict], tomada_en: str) -> dict | None:
    """La medición aceptada con frecuencia más cercana en el tiempo, a 10 minutos o menos; si no, None."""
    instante = _instante(tomada_en)
    mejor, distancia_mejor = None, None
    for m in mediciones:
        if not m.get("aceptada") or m.get("f0_hz") is None:
            continue
        distancia = abs((_instante(m["tomada_en"]) - instante).total_seconds())
        if distancia <= VENTANA_COMPARACION_S and (
            distancia_mejor is None or distancia < distancia_mejor
        ):
            mejor, distancia_mejor = m, distancia
    return mejor


def comparar(referencia: dict, mediciones: list[dict]) -> dict:
    """La referencia con la comparación contra la cámara; sin medición cercana, los tres campos son null."""
    medicion = None
    if referencia.get("medicion_id"):
        medicion = next(
            (m for m in mediciones if m["id"] == referencia["medicion_id"]), None
        )
    if medicion is None:
        medicion = medicion_mas_cercana(mediciones, referencia["tomada_en"])
    if medicion is None or medicion.get("f0_hz") is None:
        return {
            **referencia,
            "medicion_id": None,
            "f0_camara_hz": None,
            "diferencia_hz": None,
            "diferencia_pct": None,
        }
    diferencia = medicion["f0_hz"] - referencia["f0_hz"]
    return {
        **referencia,
        "medicion_id": medicion["id"],
        "f0_camara_hz": medicion["f0_hz"],
        "diferencia_hz": round(diferencia, 3),
        "diferencia_pct": round(100 * abs(diferencia) / referencia["f0_hz"], 1),
    }
