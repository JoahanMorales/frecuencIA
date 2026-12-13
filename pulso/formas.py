"""Formas de lo que ve la cámara: contornos de las zonas y trayectoria de sus centroides.

Respaldo que siempre funciona (docs/formas.md): a partir de las zonas rectangulares que
marca el operador se obtiene, con OpenCV y sin modelos, el contorno de cada zona sobre la
foto de referencia (GrabCut; si no separa nada útil, umbral; si tampoco, el rectángulo).
Un nodo con otro modelo (por ejemplo una Jetson con un segmentador) envía contornos con la
misma forma y declara su `modelo`.

Los contornos son para dibujar. La frecuencia nunca sale de ellos: sale del seguimiento
subpixel de puntos dentro de cada zona (`pulso.seguimiento`). `frecuencia_por_borde` existe
solo para medir cuánto se pierde si se usara el borde de la máscara (docs/spikes/formas.md).

Coordenadas: pixeles de la foto de referencia, origen en la esquina superior izquierda,
`x` hacia la derecha, `y` hacia abajo; el centro del primer pixel es (0, 0).
"""

from __future__ import annotations

import cv2
import numpy as np

from pulso import config
from pulso.compensacion import ReferenciasInsuficientes, compensar, relativo_entre_pisos
from pulso.espectro import estimar_f0
from pulso.seguimiento import seguir

MODELO_RESPALDO = "opencv-grabcut"
METODOS = ("grabcut", "umbral", "rectangulo")
# La trayectoria guardada es para reproducirla en pantalla, no para calcular.
PUNTOS_MAXIMOS_POR_SEGUNDO = 10.0
# Vértices como máximo por contorno (se simplifica el polígono hasta caber).
VERTICES_MAXIMOS = 64
# Margen alrededor de la zona donde se busca el objeto, como fracción de su lado menor.
MARGEN_BUSQUEDA = 0.6
MARGEN_MINIMO_PX = 8
ITERACIONES_GRABCUT = 3
# Un contorno sirve si cubre al menos esta fracción de la zona marcada y no llena la búsqueda.
COBERTURA_MINIMA = 0.5
LLENADO_MAXIMO = 0.92
# Contraste local (niveles de gris, de 0 a 255) para que un pixel cuente como objeto.
CONTRASTE_MINIMO = 6.0
CALIDAD_JPEG = 85
# Para seguir el borde cuadro a cuadro la ventana es más amplia: la cámara mueve la escena.
MARGEN_BORDE = 1.0


def _gris(cuadro):
    cuadro = np.asarray(cuadro)
    if cuadro.ndim == 3:
        cuadro = cv2.cvtColor(cuadro, cv2.COLOR_BGR2GRAY)
    if cuadro.ndim != 2:
        raise ValueError("el cuadro debe ser una imagen en escala de grises o BGR")
    if cuadro.dtype != np.uint8:
        cuadro = np.clip(np.rint(cuadro), 0, 255).astype(np.uint8)
    return np.ascontiguousarray(cuadro)


def _rect(zona, ancho, alto):
    try:
        x, y, w, h = (round(float(zona[c])) for c in ("x", "y", "ancho", "alto"))
    except (KeyError, TypeError, ValueError):
        raise ValueError("cada zona necesita `x`, `y`, `ancho` y `alto` en pixeles") from None
    if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > ancho or y + h > alto:
        raise ValueError(f"la zona x={x}, y={y}, ancho={w}, alto={h} queda fuera del cuadro de {ancho} × {alto}")
    return x, y, w, h


def _busqueda(rect, ancho, alto, margen=MARGEN_BUSQUEDA):
    """Ventana alrededor de la zona donde puede estar el objeto: (x0, y0, x1, y1)."""
    x, y, w, h = rect
    m = max(MARGEN_MINIMO_PX, round(margen * min(w, h)))
    return max(0, x - m), max(0, y - m), min(ancho, x + w + m), min(alto, y + h + m)


def _textura_local(recorte):
    """Cuánto varía la imagen alrededor de cada pixel (niveles de gris): alto donde hay
    marcas o textura, casi cero en una superficie lisa aunque cambie de tono."""
    imagen = recorte.astype(np.float32)
    detalle = imagen - cv2.GaussianBlur(imagen, (0, 0), 3.0)
    return cv2.GaussianBlur(np.abs(detalle), (0, 0), 2.0)


def _mascara_umbral(recorte, dentro):
    """Objeto = donde la textura local se parece a la del interior de la zona marcada."""
    textura = _textura_local(recorte)
    interior = textura[dentro]
    umbral = max(CONTRASTE_MINIMO, 0.5 * float(np.median(interior)) if interior.size else 0.0)
    mascara = (textura > umbral).astype(np.uint8)
    nucleo = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    return cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, nucleo)


def _mascara_grabcut(recorte, dentro):
    """GrabCut sembrado con la zona: su centro es objeto y el marco de la búsqueda, fondo."""
    alto, ancho = recorte.shape
    semilla = np.full((alto, ancho), cv2.GC_PR_BGD, np.uint8)
    semilla[dentro] = cv2.GC_PR_FGD
    filas, columnas = np.where(dentro)
    y0, y1, x0, x1 = filas.min(), filas.max() + 1, columnas.min(), columnas.max() + 1
    my, mx = max(1, (y1 - y0) // 4), max(1, (x1 - x0) // 4)
    semilla[y0 + my : y1 - my, x0 + mx : x1 - mx] = cv2.GC_FGD
    semilla[:2, :] = semilla[-2:, :] = cv2.GC_BGD
    semilla[:, :2] = semilla[:, -2:] = cv2.GC_BGD
    # GrabCut pide tres canales: gris, textura local y gradiente dan más que el gris repetido.
    gx = cv2.Sobel(recorte, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(recorte, cv2.CV_32F, 0, 1, ksize=3)
    gradiente = cv2.GaussianBlur(cv2.magnitude(gx, gy), (0, 0), 2.0)
    canales = [recorte.astype(np.float32), _textura_local(recorte), gradiente]
    imagen = np.dstack([cv2.normalize(c, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8) for c in canales])
    cv2.setRNGSeed(0)
    cv2.grabCut(
        imagen, semilla, None, np.zeros((1, 65)), np.zeros((1, 65)), ITERACIONES_GRABCUT, cv2.GC_INIT_WITH_MASK
    )
    return ((semilla == cv2.GC_FGD) | (semilla == cv2.GC_PR_FGD)).astype(np.uint8)


def _componente_de_la_zona(mascara, dentro):
    """La parte conexa de la máscara que más se solapa con la zona marcada (o None)."""
    n, etiquetas = cv2.connectedComponents(mascara, connectivity=8)
    if n <= 1:
        return None
    solape = np.bincount(etiquetas[dentro], minlength=n)
    solape[0] = 0
    if solape.max() == 0:
        return None
    return (etiquetas == int(solape.argmax())).astype(np.uint8)


def _poligono(mascara, desplazamiento=(0, 0)):
    """Contorno exterior de la máscara como polígono simplificado, (k, 2) en pixeles del cuadro."""
    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contornos:
        return None
    contorno = max(contornos, key=cv2.contourArea)
    epsilon = 0.75
    poligono = cv2.approxPolyDP(contorno, epsilon, True)
    while len(poligono) > VERTICES_MAXIMOS:
        epsilon *= 1.5
        poligono = cv2.approxPolyDP(contorno, epsilon, True)
    if len(poligono) < 3:
        return None
    return poligono.reshape(-1, 2).astype(float) + np.asarray(desplazamiento, float)


def medidas_del_poligono(puntos):
    """Área (px²), centroide (x, y) y caja (x, y, ancho, alto, enteros) de un polígono cerrado."""
    p = np.asarray(puntos, float)
    if p.ndim != 2 or p.shape[1] != 2 or len(p) < 3:
        raise ValueError("un contorno es un polígono de tres vértices o más, cada uno [x, y]")
    x, y = p[:, 0], p[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    cruz = x * y2 - x2 * y
    doble = float(cruz.sum())
    if abs(doble) < 1e-9:
        raise ValueError("el contorno no encierra área")
    cx = float(((x + x2) * cruz).sum() / (3.0 * doble))
    cy = float(((y + y2) * cruz).sum() / (3.0 * doble))
    x0, y0 = int(np.floor(x.min())), int(np.floor(y.min()))
    x1, y1 = int(np.ceil(x.max())), int(np.ceil(y.max()))
    return abs(doble) / 2.0, (cx, cy), (x0, y0, max(1, x1 - x0), max(1, y1 - y0))


def _mascara_de_zona(gris, rect, metodo, margen=MARGEN_BUSQUEDA):
    """(máscara del recorte, esquina del recorte, método que de verdad se usó)."""
    alto, ancho = gris.shape
    x, y, w, h = rect
    x0, y0, x1, y1 = _busqueda(rect, ancho, alto, margen)
    recorte = gris[y0:y1, x0:x1]
    dentro = np.zeros(recorte.shape, bool)
    dentro[y - y0 : y - y0 + h, x - x0 : x - x0 + w] = True
    orden = METODOS[METODOS.index(metodo) :]
    for intento in orden:
        if intento == "rectangulo":
            break
        try:
            mascara = _mascara_grabcut(recorte, dentro) if intento == "grabcut" else _mascara_umbral(recorte, dentro)
        except cv2.error:
            continue
        parte = _componente_de_la_zona(mascara, dentro)
        if parte is None:
            continue
        cobertura = float(parte[dentro].mean())
        llenado = float(parte.mean())
        toca_marco = bool(parte[0].any() or parte[-1].any() or parte[:, 0].any() or parte[:, -1].any())
        # Si se sale por el marco de la búsqueda no separó el objeto del fondo.
        if cobertura >= COBERTURA_MINIMA and llenado <= LLENADO_MAXIMO and not toca_marco:
            return parte, (x0, y0), intento
    return dentro.astype(np.uint8), (x0, y0), "rectangulo"


def contorno_de_zona(cuadro, zona, metodo="grabcut"):
    """Contorno de una zona sobre la foto de referencia.

    Devuelve `{puntos_px, area_px2, centroide: {x_px, y_px}, caja: {x, y, ancho, alto}, metodo}`.
    `puntos_px` es un polígono cerrado: el último vértice se une con el primero, que no se
    repite. `metodo` dice cuál se usó de verdad (`grabcut`, `umbral` o `rectangulo`).
    """
    if metodo not in METODOS:
        raise ValueError(f"método de contorno desconocido: {metodo} (use {', '.join(METODOS)})")
    gris = _gris(cuadro)
    alto, ancho = gris.shape
    rect = _rect(zona, ancho, alto)
    mascara, esquina, usado = _mascara_de_zona(gris, rect, metodo)
    poligono = _poligono(mascara, esquina)
    if poligono is None:
        x, y, w, h = rect
        poligono = np.array([[x, y], [x + w - 1, y], [x + w - 1, y + h - 1], [x, y + h - 1]], float)
        usado = "rectangulo"
    area, (cx, cy), (bx, by, bw, bh) = medidas_del_poligono(poligono)
    return {
        "puntos_px": [[round(float(px), 2), round(float(py), 2)] for px, py in poligono],
        "area_px2": round(area, 1),
        "centroide": {"x_px": round(cx, 2), "y_px": round(cy, 2)},
        "caja": {"x": bx, "y": by, "ancho": bw, "alto": bh},
        "metodo": usado,
    }


def contorno_de_mascara(mascara, zona_id, tipo, piso=None, metodo="modelo"):
    """Un contorno con la forma del contrato a partir de la máscara binaria de otro modelo.

    Para el nodo que segmenta con un modelo propio (por ejemplo una Jetson): `mascara` es
    (alto, ancho) con el objeto distinto de cero, en pixeles de la foto de referencia.
    Devuelve None si la máscara está vacía.
    """
    poligono = _poligono((np.asarray(mascara) != 0).astype(np.uint8))
    if poligono is None:
        return None
    try:
        area, (cx, cy), (bx, by, bw, bh) = medidas_del_poligono(poligono)
    except ValueError:
        return None
    return {
        "zona_id": zona_id,
        "tipo": tipo,
        "piso": piso,
        "puntos_px": [[round(float(px), 2), round(float(py), 2)] for px, py in poligono],
        "area_px2": round(area, 1),
        "centroide": {"x_px": round(cx, 2), "y_px": round(cy, 2)},
        "caja": {"x": bx, "y": by, "ancho": bw, "alto": bh},
        "metodo": metodo,
    }


def lista_de_zonas(zonas):
    """[(zona_id, tipo, piso, rectángulo)] con los pisos de abajo hacia arriba, como `seguir`."""
    pisos = list(zonas.get("pisos", []))
    if all("n" in z for z in pisos):
        pisos = sorted(pisos, key=lambda z: z["n"])
    lista = [(f"piso-{z.get('n', i + 1)}", "piso", int(z.get("n", i + 1)), z) for i, z in enumerate(pisos)]
    lista += [(f"referencia-{i + 1}", "referencia", None, z) for i, z in enumerate(zonas.get("referencias", []))]
    return lista


def contornos_de_zonas(cuadro, zonas, metodo="grabcut"):
    """Un contorno por zona del contrato (`pisos` y `referencias`), con `zona_id`, `tipo` y `piso`."""
    gris = _gris(cuadro)
    return [
        {"zona_id": zona_id, "tipo": tipo, "piso": piso, **contorno_de_zona(gris, zona, metodo)}
        for zona_id, tipo, piso, zona in lista_de_zonas(zonas)
    ]


def submuestrear(tiempos, maximo_por_segundo=PUNTOS_MAXIMOS_POR_SEGUNDO):
    """Índices de los cuadros que se guardan: nunca más de `maximo_por_segundo` por segundo."""
    t = np.asarray(tiempos, float)
    if t.size == 0:
        return np.empty(0, int)
    paso = 1.0 / float(maximo_por_segundo)
    elegidos = [0]
    for k in range(1, t.size):
        if t[k] - t[elegidos[-1]] >= paso - 1e-9:
            elegidos.append(k)
    return np.asarray(elegidos, int)


def trayectorias(seguimiento, tiempos, contornos, maximo_por_segundo=PUNTOS_MAXIMOS_POR_SEGUNDO):
    """Trayectoria del centroide de cada zona, submuestreada, para reproducirla en pantalla.

    El centroide del contorno se mueve con el promedio de los puntos seguidos en su zona
    (subpixel), no con el borde. Por zona: `{zona_id, t_s[], x_px[], y_px[]}` en pixeles de
    la foto de referencia y segundos desde el primer cuadro; incluye el movimiento de la
    cámara, que es lo que se ve. Una zona perdida lleva `perdida: true` y listas vacías.
    """
    t = np.asarray(tiempos, float)
    indices = submuestrear(t, maximo_por_segundo)
    seguidas = list(seguimiento["pisos"]) + list(seguimiento["referencias"])
    if len(seguidas) != len(contornos):
        raise ValueError("hay un contorno por zona seguida: las cantidades no coinciden")
    salida = []
    for contorno, zona in zip(contornos, seguidas):
        vivos = np.asarray(zona["vivos"], bool)
        if zona["perdida"] or not vivos.any():
            salida.append({"zona_id": contorno["zona_id"], "perdida": True, "t_s": [], "x_px": [], "y_px": []})
            continue
        puntos = np.asarray(zona["puntos"], float)[:, vivos]
        movimiento = (puntos - puntos[0]).mean(axis=1)[indices]
        cx, cy = contorno["centroide"]["x_px"], contorno["centroide"]["y_px"]
        salida.append(
            {
                "zona_id": contorno["zona_id"],
                "perdida": False,
                "t_s": [round(float(v - t[0]), 3) for v in t[indices]],
                "x_px": [round(float(cx + v), 3) for v in movimiento[:, 0]],
                "y_px": [round(float(cy + v), 3) for v in movimiento[:, 1]],
            }
        )
    return salida


def formas_de_medicion(cuadros, tiempos, zonas, metodo="grabcut", seguimiento=None):
    """Las formas de una medición con el respaldo de OpenCV, listas para `PUT /api/nodo/formas`.

    La foto de referencia es el primer cuadro. Falta `medicion_id`, que pone quien envía.
    """
    cuadros = np.asarray(cuadros)
    referencia = _gris(cuadros[0])
    contornos = contornos_de_zonas(referencia, zonas, metodo)
    if seguimiento is None:
        seguimiento = seguir(cuadros, zonas)
    return {
        "modelo": MODELO_RESPALDO,
        "foto": {"ancho_px": int(referencia.shape[1]), "alto_px": int(referencia.shape[0])},
        "contornos": contornos,
        "trayectorias": trayectorias(seguimiento, tiempos, contornos),
    }


def foto_jpeg(cuadro) -> bytes:
    """La foto de referencia en JPEG. Solo la guarda la máquina del nodo, y solo de maquetas."""
    ok, datos = cv2.imencode(".jpg", _gris(cuadro), [cv2.IMWRITE_JPEG_QUALITY, CALIDAD_JPEG])
    if not ok:
        raise ValueError("no se pudo codificar la foto de referencia")
    return datos.tobytes()


# --- Lo que NO se usa para medir: la frecuencia a partir del borde de la máscara ---


def serie_del_borde(cuadros, zona):
    """Posición horizontal del borde de la máscara de una zona, cuadro por cuadro (px).

    En cada cuadro se segmenta la zona por umbral y se toma el centroide del polígono de
    su contorno: una posición que solo depende de dónde cae el borde. NaN si no hay máscara.
    """
    cuadros = np.asarray(cuadros)
    alto, ancho = cuadros.shape[1:3]
    rect = _rect(zona, ancho, alto)
    serie = np.full(len(cuadros), np.nan)
    for k, cuadro in enumerate(cuadros):
        mascara, esquina, usado = _mascara_de_zona(_gris(cuadro), rect, "umbral", MARGEN_BORDE)
        if usado == "rectangulo":
            continue
        contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not contornos:
            continue
        momentos = cv2.moments(max(contornos, key=cv2.contourArea))
        if momentos["m00"] > 0:
            serie[k] = momentos["m10"] / momentos["m00"] + esquina[0]
    return serie


def _f0(relativo, tiempos, banda):
    if not np.isfinite(relativo).all():
        return {"f0_hz": None, "motivo": "hay cuadros sin máscara o sin puntos"}
    try:
        estimado = estimar_f0(relativo, np.asarray(tiempos, float), banda=banda)
    except ValueError as error:
        return {"f0_hz": None, "motivo": str(error)}
    return {
        "f0_hz": float(estimado["f0_hz"]) if estimado["f0_hz"] is not None else None,
        "incertidumbre_hz": estimado["incertidumbre_hz"],
        "golpes_validos": int(estimado["golpes_validos"]),
        "suficiente": bool(estimado["suficiente"]),
        "motivo": estimado["motivo"],
    }


def frecuencia_desde_series(pisos_x, referencias_x, tiempos, banda=config.BANDA_HZ):
    """Frecuencia a partir de una posición horizontal por zona y por cuadro (px).

    `pisos_x` (piso × cuadro, de abajo hacia arriba) y `referencias_x` (referencia × cuadro).
    La cámara se quita restando el promedio de las referencias (solo traslación: con una
    posición por zona no hay más); después va el mismo cálculo de `pulso.espectro`.
    Sirve para medir máscaras (el borde, o un modelo de segmentación), no para producción.
    """
    pisos = np.asarray(pisos_x, float)
    referencias = np.asarray(referencias_x, float)
    camara = (referencias - referencias[:, :1]).mean(axis=0)
    sin_camara = pisos - pisos[:, :1] - camara
    return {**_f0(relativo_entre_pisos(sin_camara), tiempos, banda), "series_px": sin_camara}


def frecuencia_por_borde(cuadros, tiempos, zonas, banda=config.BANDA_HZ):
    """La frecuencia que saldría usando solo el borde de la máscara de cada zona."""
    lista = lista_de_zonas(zonas)
    pisos = [serie_del_borde(cuadros, z) for _, tipo, _, z in lista if tipo == "piso"]
    referencias = [serie_del_borde(cuadros, z) for _, tipo, _, z in lista if tipo == "referencia"]
    return frecuencia_desde_series(pisos, referencias, tiempos, banda)


def frecuencia_desde_seguimiento(seguimiento, tiempos, banda=config.BANDA_HZ):
    """La frecuencia como la calcula el motor: puntos seguidos, cámara compensada, espectro."""
    try:
        compensado = compensar(seguimiento)
    except (ReferenciasInsuficientes, ValueError) as error:
        return {"f0_hz": None, "motivo": str(error)}
    return {**_f0(relativo_entre_pisos(compensado["pisos_px"]), tiempos, banda), "series_px": compensado["pisos_px"]}


def frecuencia_por_puntos(cuadros, tiempos, zonas, banda=config.BANDA_HZ):
    """Seguimiento subpixel de puntos dentro de cada zona (Lucas-Kanade) y su frecuencia."""
    return frecuencia_desde_seguimiento(seguir(np.asarray(cuadros), zonas), tiempos, banda)
