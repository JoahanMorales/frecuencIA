"""Compensación del movimiento de la cámara y movimiento relativo (IDEA.md §5, paso 3).

Las zonas de referencia no se mueven en el mundo: lo que se muevan en la imagen es la
cámara. Por cuadro se ajusta una transformación de similitud (traslación y rotación, más
un factor de escala cercano a 1) que lleva los puntos de referencia del primer cuadro a
donde están ahora, por mínimos cuadrados robustos sobre **todos** los puntos, no sobre la
mediana de cada zona. Su inversa se aplica a los puntos de los pisos y después se resta
piso contra piso. El residuo del ajuste dice cuánto se puede confiar en la compensación.

Punto de partida: el `camera_motion` / `apply_affine` que el equipo probó en simulación
(base de conocimiento, commit 38f6cf3: verificación hacia atrás y afín parcial con tres o
más referencias).
"""

from __future__ import annotations

import numpy as np

REFERENCIAS_MINIMAS = 3
# Ajuste robusto: mínimos cuadrados repesados con la función de Huber.
ITERACIONES_ROBUSTAS = 8
# Escala mínima del residuo (px): por debajo, todos los puntos pesan igual.
PISO_ESCALA_PX = 0.02
_HUBER = 1.345


class ReferenciasInsuficientes(ValueError):
    """No hay tres zonas de referencia útiles: no se puede separar la cámara del edificio."""


def ajustar_similitud(origen, destino):
    """Similitud robusta que lleva `origen` (k × 2) a `destino` (k × 2).

    Devuelve `(a, b, tx, ty)` con x' = a·x − b·y + tx, y' = b·x + a·y + ty, y el residuo
    (raíz del promedio de los cuadrados, con los pesos robustos) en pixeles.
    """
    p = np.asarray(origen, dtype=float)
    q = np.asarray(destino, dtype=float)
    centro = p.mean(axis=0)
    x, y = (p - centro).T
    k = len(p)
    matriz = np.zeros((2 * k, 4))
    matriz[:k] = np.column_stack([x, -y, np.ones(k), np.zeros(k)])
    matriz[k:] = np.column_stack([y, x, np.zeros(k), np.ones(k)])
    objetivo = np.concatenate([q[:, 0], q[:, 1]])
    pesos = np.ones(k)
    for _ in range(ITERACIONES_ROBUSTAS):
        raiz = np.sqrt(np.concatenate([pesos, pesos]))
        solucion, *_ = np.linalg.lstsq(matriz * raiz[:, None], objetivo * raiz, rcond=None)
        resto = (matriz @ solucion - objetivo).reshape(2, k)
        distancia = np.hypot(resto[0], resto[1])
        escala = max(1.4826 * float(np.median(distancia)), PISO_ESCALA_PX)
        nuevos = np.minimum(1.0, _HUBER * escala / np.maximum(distancia, 1e-12))
        if np.allclose(nuevos, pesos, atol=1e-4):
            pesos = nuevos
            break
        pesos = nuevos
    a, b, tx, ty = solucion
    # Deshace el centrado: la traslación queda referida al origen del cuadro.
    tx -= a * centro[0] - b * centro[1]
    ty -= b * centro[0] + a * centro[1]
    residuo = float(np.sqrt((pesos * distancia**2).sum() / pesos.sum()))
    return (float(a), float(b), float(tx), float(ty)), residuo


def _quitar_camara(puntos, similitud):
    """Aplica la inversa de la similitud: devuelve los puntos al sistema del primer cuadro."""
    a, b, tx, ty = similitud
    x, y = puntos[:, 0] - tx, puntos[:, 1] - ty
    d = a * a + b * b
    return np.column_stack([(a * x + b * y) / d, (-b * x + a * y) / d])


def compensar(seguimiento):
    """Quita el movimiento de la cámara a los pisos usando las zonas de referencia.

    `seguimiento` es lo que devuelve `pulso.seguimiento.seguir` con las zonas del contrato.
    Devuelve `pisos_px` (piso × cuadro: desplazamiento horizontal ya sin cámara, respecto
    al primer cuadro; NaN en un piso perdido), `residuo_px` (por cuadro), `rotacion_rad`,
    `traslacion_px` (cuadro × 2, movimiento del centro de las referencias), `escala`,
    `referencias_usadas`, `puntos_de_referencia` y `pisos_perdidos`.

    Con menos de tres zonas de referencia útiles lanza `ReferenciasInsuficientes`: no
    devuelve la señal cruda como si fuera compensada.
    """
    referencias = list(seguimiento.get("referencias", []))
    utiles = [r for r in referencias if not r["perdida"] and int(np.sum(r["vivos"])) > 0]
    if len(utiles) < REFERENCIAS_MINIMAS:
        perdidas = len(referencias) - len(utiles)
        detalle = f" ({perdidas} se perdieron durante el seguimiento)" if perdidas else ""
        raise ReferenciasInsuficientes(
            f"no se puede compensar el movimiento de la cámara: hay {len(utiles)} zonas de "
            f"referencia útiles{detalle} y se necesitan tres o más, a ambos lados de la torre "
            "y sobre algo que no se mueva"
        )
    pisos = list(seguimiento.get("pisos", []))
    if not pisos:
        raise ValueError("no hay pisos que compensar")

    ref = np.concatenate([np.asarray(r["puntos"], dtype=float)[:, r["vivos"]] for r in utiles], axis=1)
    n = ref.shape[0]
    centro = ref[0].mean(axis=0)
    residuo = np.empty(n)
    rotacion = np.empty(n)
    escala = np.empty(n)
    traslacion = np.empty((n, 2))
    similitudes = []
    for k in range(n):
        similitud, residuo[k] = ajustar_similitud(ref[0], ref[k])
        a, b, tx, ty = similitud
        similitudes.append(similitud)
        rotacion[k] = np.arctan2(b, a)
        escala[k] = np.hypot(a, b)
        traslacion[k] = (a * centro[0] - b * centro[1] + tx - centro[0], b * centro[0] + a * centro[1] + ty - centro[1])

    pisos_px = np.full((len(pisos), n), np.nan)
    perdidos = []
    for i, piso in enumerate(pisos):
        vivos = np.asarray(piso["vivos"], bool)
        if piso["perdida"] or not vivos.any():
            perdidos.append(i)
            continue
        puntos = np.asarray(piso["puntos"], dtype=float)[:, vivos]
        for k in range(n):
            pisos_px[i, k] = (_quitar_camara(puntos[k], similitudes[k])[:, 0] - puntos[0, :, 0]).mean()
        pisos_px[i] -= pisos_px[i, 0]

    return {
        "pisos_px": pisos_px,
        "residuo_px": residuo,
        "rotacion_rad": rotacion,
        "escala": escala,
        "traslacion_px": traslacion,
        "referencias_usadas": len(utiles),
        "puntos_de_referencia": int(ref.shape[1]),
        "pisos_perdidos": perdidos,
    }


def relativo_entre_pisos(pisos_px):
    """Movimiento relativo: cada piso respecto al de abajo y el primero respecto a la base.

    `pisos_px` va de abajo hacia arriba (piso × cuadro), ya compensado: la base es la mesa,
    que tras la compensación está en cero. Un piso perdido (NaN) deja en NaN su serie y la
    del piso de arriba.
    """
    pisos = np.asarray(pisos_px, dtype=float)
    if pisos.ndim != 2:
        raise ValueError("`pisos_px` debe ser un arreglo piso × cuadro")
    relativo = pisos.copy()
    relativo[1:] -= pisos[:-1]
    return relativo
