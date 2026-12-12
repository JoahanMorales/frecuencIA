"""Seguimiento de puntos por zonas con Lucas-Kanade piramidal (IDEA.md §5, paso 1).

Cada zona es un rectángulo `x, y, ancho, alto` en pixeles del cuadro. Dentro de cada una
se eligen buenos puntos (esquinas) en el primer cuadro y se siguen con precisión subpixel
en todos los demás. Siempre se compara contra el primer cuadro, para que el error no se
acumule de un cuadro a otro; la posición del cuadro anterior solo sirve de punto de partida.
Un punto que falla la verificación hacia atrás queda perdido desde ese cuadro.

Desplazamientos en pixeles y solo en horizontal: aquí no se compensa la cámara
(eso es `pulso.compensacion`).
"""

from __future__ import annotations

import cv2
import numpy as np

# Una zona que pierde más de esta fracción de sus puntos se marca como perdida.
FRACCION_MAXIMA_PERDIDA = 0.30
PUNTOS_MAXIMOS_POR_ZONA = 40
# Con menos puntos que estos al empezar, la zona no tiene textura que seguir.
PUNTOS_MINIMOS_POR_ZONA = 6
DISTANCIA_MINIMA_PX = 3
# Autovalor mínimo de la matriz de gradientes (imagen de 0 a 1, vecindad de 5 × 5) para
# aceptar una esquina. Es un umbral absoluto: en un fondo liso el ruido del sensor no pasa.
ESQUINA_MINIMA = 2e-3
VENTANA_LK = (21, 21)
NIVELES_PIRAMIDE = 3
# Ida y vuelta: si al seguir el punto de regreso no cae donde empezó, se descarta.
ERROR_IDA_Y_VUELTA_PX = 0.5

_CRITERIO = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.001)


def _rectangulo(zona, alto, ancho):
    try:
        x, y, w, h = (int(round(float(zona[c]))) for c in ("x", "y", "ancho", "alto"))
    except (KeyError, TypeError, ValueError):
        raise ValueError("cada zona necesita `x`, `y`, `ancho` y `alto` en pixeles") from None
    if w < 8 or h < 8:
        raise ValueError("una zona debe medir al menos 8 × 8 pixeles")
    if x < 0 or y < 0 or x + w > ancho or y + h > alto:
        raise ValueError(f"la zona x={x}, y={y}, ancho={w}, alto={h} queda fuera del cuadro de {ancho} × {alto}")
    return x, y, w, h


def _buenos_puntos(gris, rect):
    """Esquinas dentro del rectángulo, de la más fuerte a la más débil. Arreglo (k, 2)."""
    x, y, w, h = rect
    mascara = np.zeros(gris.shape, np.uint8)
    mascara[y : y + h, x : x + w] = 255
    esquinas = cv2.goodFeaturesToTrack(
        gris, PUNTOS_MAXIMOS_POR_ZONA, 0.02, DISTANCIA_MINIMA_PX, mask=mascara, blockSize=5
    )
    if esquinas is None:
        return np.empty((0, 2), np.float32)
    puntos = esquinas.reshape(-1, 2)
    fuerza = cv2.cornerMinEigenVal(gris.astype(np.float32) / 255.0, 5, ksize=3)
    columnas = np.clip(np.rint(puntos[:, 0]).astype(int), 0, gris.shape[1] - 1)
    filas = np.clip(np.rint(puntos[:, 1]).astype(int), 0, gris.shape[0] - 1)
    puntos = puntos[fuerza[filas, columnas] >= ESQUINA_MINIMA]
    if len(puntos):
        puntos = cv2.cornerSubPix(gris, puntos.reshape(-1, 1, 2).copy(), (3, 3), (-1, -1), _CRITERIO).reshape(-1, 2)
        # El refinado subpixel puede sacar un punto del rectángulo: ese ya no es de la zona.
        dentro = (puntos[:, 0] >= x) & (puntos[:, 0] <= x + w) & (puntos[:, 1] >= y) & (puntos[:, 1] <= y + h)
        puntos = puntos[dentro]
    return puntos.astype(np.float32)


def _zona_seguida(zona, puntos, vivos, n_cuadros):
    """Resumen de una zona: puntos por cuadro, desplazamiento horizontal y sobrevivientes."""
    iniciales = puntos.shape[1]
    sobrevivientes = int(vivos.sum())
    motivo = None
    if iniciales < PUNTOS_MINIMOS_POR_ZONA:
        motivo = (
            f"zona sin textura que seguir: {iniciales} puntos útiles "
            f"(se necesitan {PUNTOS_MINIMOS_POR_ZONA}); márquela sobre una superficie con marcas o contraste"
        )
    elif iniciales - sobrevivientes > FRACCION_MAXIMA_PERDIDA * iniciales:
        pct = 100.0 * (iniciales - sobrevivientes) / iniciales
        motivo = (
            f"se perdieron {iniciales - sobrevivientes} de {iniciales} puntos ({pct:.0f} %, "
            f"el máximo es {100 * FRACCION_MAXIMA_PERDIDA:.0f} %): revise la luz, el enfoque o que nada tape la zona"
        )
    if motivo is None:
        desplazamiento = (puntos[:, vivos, 0] - puntos[0, vivos, 0]).mean(axis=1)
    else:
        # Una zona perdida no reporta movimiento: ni cero ni un promedio de pocos puntos.
        desplazamiento = np.full(n_cuadros, np.nan)
    return {
        "zona": dict(zona),
        "puntos": puntos,
        "vivos": vivos,
        "puntos_iniciales": iniciales,
        "puntos_sobrevivientes": sobrevivientes,
        "desplazamiento_x_px": desplazamiento,
        "perdida": motivo is not None,
        "motivo": motivo,
    }


def seguir(cuadros, zonas):
    """Sigue buenos puntos dentro de cada zona a lo largo de `cuadros`.

    `cuadros`: arreglo (n, alto, ancho) en escala de grises, o (n, alto, ancho, 3) en BGR.
    `zonas`: las zonas del contrato, `{"pisos": [...], "referencias": [...]}`, o una lista
    de rectángulos `{x, y, ancho, alto}`.

    Devuelve, por zona: `puntos` (cuadro × punto × 2, en pixeles; NaN desde el cuadro en
    que el punto se pierde), `vivos` (puntos que llegaron al final), `puntos_iniciales`,
    `puntos_sobrevivientes`, `desplazamiento_x_px` (promedio horizontal de los
    sobrevivientes respecto al primer cuadro), `perdida` y `motivo`. Con el diccionario
    del contrato devuelve `{"cuadros": n, "pisos": [...], "referencias": [...]}` (los pisos
    ordenados de abajo hacia arriba por `n`); con una lista, una lista en el mismo orden.
    """
    cuadros = np.asarray(cuadros)
    if cuadros.ndim == 4:
        cuadros = np.stack([cv2.cvtColor(c, cv2.COLOR_BGR2GRAY) for c in cuadros])
    if cuadros.ndim != 3 or cuadros.shape[0] < 2:
        raise ValueError("se necesitan al menos 2 cuadros en escala de grises (n, alto, ancho)")
    if cuadros.dtype != np.uint8:
        cuadros = np.clip(np.rint(cuadros), 0, 255).astype(np.uint8)
    n, alto, ancho = cuadros.shape

    if isinstance(zonas, dict):
        pisos = list(zonas.get("pisos", []))
        if all("n" in z for z in pisos):
            pisos = sorted(pisos, key=lambda z: z["n"])
        referencias = list(zonas.get("referencias", []))
        lista = pisos + referencias
    else:
        pisos = referencias = None
        lista = list(zonas)
    if not lista:
        raise ValueError("no hay zonas que seguir")

    primero = np.ascontiguousarray(cuadros[0])
    iniciales = [_buenos_puntos(primero, _rectangulo(z, alto, ancho)) for z in lista]
    cortes = np.cumsum([0] + [len(p) for p in iniciales])
    total = int(cortes[-1])
    trayectorias = np.full((n, total, 2), np.nan, np.float32)
    vivos = np.ones(total, bool)

    if total:
        p0 = np.concatenate(iniciales).reshape(-1, 1, 2)
        trayectorias[0] = p0[:, 0]
        actual = p0.copy()
        for k in range(1, n):
            cuadro = np.ascontiguousarray(cuadros[k])
            p1, ok, _ = cv2.calcOpticalFlowPyrLK(
                primero, cuadro, p0, actual.copy(), winSize=VENTANA_LK, maxLevel=NIVELES_PIRAMIDE,
                criteria=_CRITERIO, flags=cv2.OPTFLOW_USE_INITIAL_FLOW,
            )
            regreso, ok_regreso, _ = cv2.calcOpticalFlowPyrLK(
                cuadro, primero, p1, p0.copy(), winSize=VENTANA_LK, maxLevel=NIVELES_PIRAMIDE,
                criteria=_CRITERIO, flags=cv2.OPTFLOW_USE_INITIAL_FLOW,
            )
            error = np.linalg.norm((regreso - p0)[:, 0], axis=1)
            dentro = (
                (p1[:, 0, 0] >= 0) & (p1[:, 0, 0] <= ancho - 1) & (p1[:, 0, 1] >= 0) & (p1[:, 0, 1] <= alto - 1)
            )
            bien = (ok.ravel() == 1) & (ok_regreso.ravel() == 1) & (error <= ERROR_IDA_Y_VUELTA_PX) & dentro
            vivos &= bien & np.isfinite(p1[:, 0]).all(axis=1)
            trayectorias[k, vivos] = p1[vivos, 0]
            # Los perdidos se quedan donde estaban: ya no cuentan, pero LK necesita un punto válido.
            actual[vivos] = p1[vivos]

    seguidas = [
        _zona_seguida(z, trayectorias[:, a:b].astype(float), vivos[a:b].copy(), n)
        for z, a, b in zip(lista, cortes[:-1], cortes[1:])
    ]
    if pisos is None:
        return seguidas
    return {"cuadros": n, "pisos": seguidas[: len(pisos)], "referencias": seguidas[len(pisos) :]}
