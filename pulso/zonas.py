"""Zonas de seguimiento: carga, guardado y validación (docs/CONTRATO.md, «Zonas»).

Las zonas van en pixeles del cuadro, enteros; `(x, y)` es la esquina superior izquierda.
Al menos un piso (`n` desde 1, sin repetir) y tres zonas de referencia.
"""

from __future__ import annotations

import json
from pathlib import Path

PISOS_MINIMOS = 1
REFERENCIAS_MINIMAS = 3


def _entero(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _rectangulo(zona, nombre, ancho, alto):
    if not isinstance(zona, dict):
        raise ValueError(f"{nombre}: debe ser un rectángulo con x, y, ancho y alto")
    for campo in ("x", "y", "ancho", "alto"):
        if not _entero(zona.get(campo)):
            raise ValueError(f"{nombre}: «{campo}» debe ser un número entero de pixeles")
    if zona["ancho"] <= 0 or zona["alto"] <= 0:
        raise ValueError(f"{nombre}: el rectángulo no tiene tamaño (ancho y alto deben ser mayores que 0)")
    if zona["x"] < 0 or zona["y"] < 0 or zona["x"] + zona["ancho"] > ancho or zona["y"] + zona["alto"] > alto:
        raise ValueError(
            f"{nombre}: queda fuera del cuadro de {ancho} × {alto} pixeles; vuelva a marcarlo sobre la imagen"
        )


def comprobar_cantidades(zonas):
    """Falla si falta un piso o hay menos de tres referencias (no necesita el tamaño del cuadro)."""
    if not isinstance(zonas, dict):
        raise ValueError("las zonas deben ser un objeto con «pisos» y «referencias»")
    pisos = zonas.get("pisos") or []
    referencias = zonas.get("referencias") or []
    if len(pisos) < PISOS_MINIMOS:
        raise ValueError("marque al menos un piso")
    if len(referencias) < REFERENCIAS_MINIMAS:
        raise ValueError(
            f"hacen falta al menos tres zonas de referencia y hay {len(referencias)}: márquelas "
            "sobre la mesa, a ambos lados de la torre, en algo que no se mueva"
        )
    return pisos, referencias


def validar(zonas, ancho, alto):
    """Comprueba las zonas contra el tamaño del cuadro. Devuelve las mismas zonas.

    Lanza `ValueError`, con un mensaje en español que dice qué corregir, si falta un piso,
    hay menos de tres referencias, se repite un número de piso o un rectángulo no tiene
    tamaño o se sale del cuadro.
    """
    pisos, referencias = comprobar_cantidades(zonas)
    numeros = []
    for i, piso in enumerate(pisos, 1):
        _rectangulo(piso, f"piso {i}", ancho, alto)
        n = piso.get("n")
        if not _entero(n) or n < 1:
            raise ValueError(f"piso {i}: «n» debe ser un entero desde 1 (1 es el más bajo)")
        numeros.append(n)
    if len(set(numeros)) != len(numeros):
        raise ValueError("se repite un número de piso: cada piso lleva su propio «n»")
    for i, referencia in enumerate(referencias, 1):
        _rectangulo(referencia, f"referencia {i}", ancho, alto)
    return zonas


def cargar(ruta):
    """Lee las zonas de un JSON con la forma del contrato (sin validar contra un cuadro)."""
    ruta = Path(ruta)
    try:
        zonas = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"no existe el archivo de zonas {ruta}") from None
    except json.JSONDecodeError as error:
        raise ValueError(f"el archivo de zonas {ruta} no es un JSON válido: {error}") from None
    if not isinstance(zonas, dict) or "pisos" not in zonas or "referencias" not in zonas:
        raise ValueError(f"el archivo de zonas {ruta} debe traer «pisos» y «referencias»")
    return zonas


def guardar(zonas, ruta):
    """Guarda las zonas en JSON con la forma del contrato."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(zonas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta
