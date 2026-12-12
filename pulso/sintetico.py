"""Video sintético de una torre a escala golpeada, con la verdad para validar el motor.

No genera senoides estables: la torre responde a cada golpe con oscilación libre
amortiguada, la cámara se mueve más que la estructura, los tiempos de cuadro son
irregulares y se pierden cuadros (IDEA.md §5, validación sintética).

Todo lo que sale de aquí es `origen: sintetico` y `demo_data: true`.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field, replace
from pathlib import Path

import cv2
import numpy as np

MODOS_CAMARA = ("fija", "senoidal", "aleatorio")
CASOS = {"sano": 4.2, "amarillo": 3.9, "rojo": 3.4}

_FONDO = 118.0
_MARGEN_ZONA = 6
_BORDE_PISO = 5
_RELLENO_PISO = 8


@dataclass(frozen=True)
class ParametrosSinteticos:
    """Parámetros del video. Las unidades van en el nombre."""

    pisos: int = 3
    duracion_s: float = 20.0
    fps: float = 30.0
    # Frecuencia a la que oscila la torre después de cada golpe.
    f_edificio_hz: float = 4.2
    # Fracción del amortiguamiento crítico, de 0.02 a 0.08.
    amortiguamiento: float = 0.05
    # Amplitud del último piso justo después de un golpe, de 0.2 a 2 pixeles.
    amplitud_px: float = 1.5
    golpes_s: tuple = (1.5, 5.0, 8.5, 12.0, 15.5)
    # Cuánto varía la fuerza de un golpe a otro (0 = todos iguales).
    variacion_golpes: float = 0.2
    modo_camara: str = "senoidal"
    f_camara_hz: float = 1.3
    amplitud_camara_px: float = 4.0
    rotacion_camara_grados: float = 0.3
    jitter_ms: float = 3.0
    fraccion_perdidos: float = 0.02
    # Desviación estándar del ruido del sensor, en niveles de gris.
    ruido: float = 2.0
    # Variación lenta de la ganancia (0.05 = ±5 %).
    cambio_brillo: float = 0.05
    referencias: int = 4
    ancho: int = 320
    alto: int = 240
    semilla: int = 0


@dataclass
class VideoSintetico:
    """Cuadros en escala de grises (n, alto, ancho), sus tiempos reales y la verdad."""

    cuadros: np.ndarray
    tiempos_s: np.ndarray
    verdad: dict = field(default_factory=dict)


def parametros_caso(nombre: str, **cambios) -> ParametrosSinteticos:
    """Casos de la validación: «sano» 4.2 Hz, «amarillo» 3.9 Hz, «rojo» 3.4 Hz."""
    if nombre not in CASOS:
        raise ValueError(f"caso desconocido: {nombre!r}; use uno de {sorted(CASOS)}")
    return replace(ParametrosSinteticos(f_edificio_hz=CASOS[nombre]), **cambios)


def tiempos_de_cuadros(duracion_s, fps, jitter_ms=0.0, fraccion_perdidos=0.0, rng=None):
    """Instantes reales de los cuadros: rejilla nominal con jitter y cuadros perdidos."""
    rng = np.random.default_rng() if rng is None else rng
    n = round(duracion_s * fps)
    t = np.arange(n) / fps
    if jitter_ms > 0:
        desvio = rng.normal(0.0, jitter_ms / 1000.0, n)
        t = t + np.clip(desvio, -0.4 / fps, 0.4 / fps)
        t[0] = 0.0
    if fraccion_perdidos > 0 and n > 2:
        perdido = rng.random(n) < fraccion_perdidos
        perdido[[0, -1]] = False
        t = t[~perdido]
    return t


def respuesta_a_golpes(tiempos, golpes_s, f_hz, amortiguamiento, amplitudes=1.0):
    """Oscilación libre amortiguada tras cada golpe, sumada (respuesta lineal).

    Cada golpe k aporta `A_k · exp(-σ·τ) · sin(2π·f_k·τ)` para τ = t − t_k ≥ 0, con
    σ = 2π·f_k·ζ / √(1 − ζ²). `f_hz` es la frecuencia a la que oscila (la amortiguada),
    que es la que mide el motor; puede ser un valor o uno por golpe. `amplitudes` es la
    envolvente al momento del golpe.
    """
    t = np.asarray(tiempos, dtype=float)
    golpes = np.atleast_1d(np.asarray(golpes_s, dtype=float))
    f = np.broadcast_to(np.asarray(f_hz, dtype=float), golpes.shape)
    a = np.broadcast_to(np.asarray(amplitudes, dtype=float), golpes.shape)
    x = np.zeros_like(t)
    for t_k, f_k, a_k in zip(golpes, f, a):
        tau = t - t_k
        vivo = tau >= 0
        sigma = 2 * np.pi * f_k * amortiguamiento / np.sqrt(1 - amortiguamiento**2)
        x[vivo] += a_k * np.exp(-sigma * tau[vivo]) * np.sin(2 * np.pi * f_k * tau[vivo])
    return x


def _validar(p: ParametrosSinteticos) -> None:
    if p.modo_camara not in MODOS_CAMARA:
        raise ValueError(f"modo de cámara desconocido: {p.modo_camara!r}; use uno de {MODOS_CAMARA}")
    if not 0.02 <= p.amortiguamiento <= 0.08:
        raise ValueError("el amortiguamiento va de 0.02 a 0.08 (2 a 8 %)")
    if not 0.2 <= p.amplitud_px <= 2.0:
        raise ValueError("la amplitud de la torre va de 0.2 a 2 pixeles")
    if p.pisos < 1:
        raise ValueError("la torre necesita al menos un piso")
    if p.referencias < 3:
        raise ValueError("se necesitan tres o más zonas de referencia")
    if p.f_edificio_hz >= p.fps / 2:
        raise ValueError("f_edificio_hz debe quedar por debajo de la mitad de los cuadros por segundo")
    if p.ancho < 240 or p.alto < 180:
        raise ValueError("el cuadro mínimo es de 240 × 180 pixeles")


def _textura(alto, ancho, rng):
    """Manchas suaves de alto contraste: esquinas que Lucas-Kanade sigue con precisión subpixel."""
    ruido = rng.random((alto, ancho)).astype(np.float32)
    suave = cv2.GaussianBlur(ruido, (0, 0), 1.6)
    suave = (suave - suave.mean()) / (suave.std() + 1e-9)
    return np.clip(_FONDO + 55.0 * suave, 10, 245).astype(np.float32)


def _disposicion(p: ParametrosSinteticos):
    """Rectángulos (x, y, ancho, alto) de los pisos, de abajo hacia arriba, y de las referencias."""
    ancho_piso = int(p.ancho * 0.25)
    x_piso = (p.ancho - ancho_piso) // 2
    suelo = int(p.alto * 0.86)
    techo = int(p.alto * 0.10)
    paso = (suelo - techo) // p.pisos
    alto_piso = max(12, int(paso * 0.72))
    pisos = [(x_piso, suelo - (i + 1) * paso, ancho_piso, alto_piso) for i in range(p.pisos)]

    # Referencias a ambos lados de la torre, a la altura de la mesa y hacia arriba.
    lado = int(p.ancho * 0.16)
    alto_ref = int(p.alto * 0.16)
    por_lado = (p.referencias + 1) // 2
    hueco = (suelo - techo - por_lado * alto_ref) // max(1, por_lado)
    referencias = []
    for k in range(p.referencias):
        izquierda = k % 2 == 0
        fila = k // 2
        x = int(p.ancho * 0.05) if izquierda else p.ancho - int(p.ancho * 0.05) - lado
        y = suelo - alto_ref - fila * (alto_ref + hueco)
        referencias.append((x, y, lado, alto_ref))
    return pisos, referencias


def _zona(rect, n=None):
    x, y, ancho, alto = rect
    zona = {
        "x": x + _MARGEN_ZONA,
        "y": y + _MARGEN_ZONA,
        "ancho": ancho - 2 * _MARGEN_ZONA,
        "alto": alto - 2 * _MARGEN_ZONA,
    }
    return zona if n is None else {"n": n, **zona}


def _movimiento_camara(p: ParametrosSinteticos, t, rng):
    """Traslación (px) y rotación (rad) de la cámara; arrancan en cero para que las zonas valgan."""
    rot = np.deg2rad(p.rotacion_camara_grados)
    if p.modo_camara == "fija":
        cero = np.zeros_like(t)
        return cero, cero.copy(), cero.copy()
    if p.modo_camara == "senoidal":
        w = 2 * np.pi * p.f_camara_hz * t
        dx = p.amplitud_camara_px * np.sin(w)
        dy = 0.4 * p.amplitud_camara_px * np.sin(w + 0.9)
        dy = dy - dy[0]
        giro = rot * np.sin(w + 0.4)
        return dx, dy, giro - giro[0]

    def paseo(amplitud):
        # Suma de senoides lentas con fase al azar: evaluable en tiempos irregulares.
        frecuencias = rng.uniform(0.1, 1.5, 8)
        fases = rng.uniform(0, 2 * np.pi, 8)
        pesos = rng.uniform(0.5, 1.0, 8) / frecuencias**0.5
        y = sum(a * np.sin(2 * np.pi * f * t + ph) for a, f, ph in zip(pesos, frecuencias, fases))
        y = y - y[0]
        return amplitud * y / (np.abs(y).max() + 1e-12)

    return paseo(p.amplitud_camara_px), paseo(0.4 * p.amplitud_camara_px), paseo(rot)


def _correr(transformada, frecuencias, dx, n):
    """Desplaza el recorte `dx` pixeles en horizontal, exacto para una textura suave."""
    fase = np.exp(-2j * np.pi * frecuencias * dx)
    return np.fft.irfft(transformada * fase, n=n, axis=1).astype(np.float32)


def generar(parametros: ParametrosSinteticos | None = None, **cambios) -> VideoSintetico:
    """Genera el video. `generar(modo_camara="aleatorio")` o `generar(parametros_caso("rojo"))`."""
    p = replace(parametros or ParametrosSinteticos(), **cambios)
    _validar(p)
    rng = np.random.default_rng(p.semilla)

    t = tiempos_de_cuadros(p.duracion_s, p.fps, p.jitter_ms, p.fraccion_perdidos, rng)
    perdidos = round(p.duracion_s * p.fps) - t.size
    golpes = np.asarray(p.golpes_s, dtype=float)
    fuerza = 1.0 - p.variacion_golpes * rng.random(golpes.size)
    amplitudes = np.clip(p.amplitud_px * fuerza, 0.2, 2.0) if golpes.size else fuerza

    # Primer modo: el desplazamiento crece con la altura; el último piso lleva la amplitud completa.
    q = respuesta_a_golpes(t, golpes, p.f_edificio_hz, p.amortiguamiento, amplitudes)
    forma = np.sin(0.5 * np.pi * np.arange(1, p.pisos + 1) / p.pisos)
    torre = q[:, None] * forma[None, :]
    cam_dx, cam_dy, cam_rot = _movimiento_camara(p, t, rng)

    rect_pisos, rect_refs = _disposicion(p)
    mundo = np.full((p.alto, p.ancho), _FONDO, np.float32)
    suelo = max(y + alto for _, y, _, alto in rect_pisos)
    mundo[suelo:, :] = _FONDO - 30.0
    for x, y, ancho, alto in rect_refs:
        mundo[y : y + alto, x : x + ancho] = _textura(alto, ancho, rng)
    # Cada piso es un recorte con fondo plano alrededor y bordes laterales suaves, para
    # poder desplazarlo una fracción de pixel de forma exacta (corrimiento de fase en Fourier).
    recortes = []
    for x, y, ancho, alto in rect_pisos:
        rampa = 0.5 - 0.5 * np.cos(np.pi * (np.arange(_BORDE_PISO) + 0.5) / _BORDE_PISO)
        peso = np.ones(ancho, np.float32)
        peso[:_BORDE_PISO], peso[-_BORDE_PISO:] = rampa, rampa[::-1]
        recorte = np.zeros((alto, ancho + 2 * _RELLENO_PISO))
        recorte[:, _RELLENO_PISO:-_RELLENO_PISO] = (_textura(alto, ancho, rng) - _FONDO) * peso
        frecuencias = np.fft.rfftfreq(recorte.shape[1])
        transformada = np.fft.rfft(recorte, axis=1)
        recortes.append((x - _RELLENO_PISO, y, transformada, frecuencias, recorte.shape[1]))

    centro = np.array([(p.ancho - 1) / 2.0, (p.alto - 1) / 2.0])
    fase_brillo = rng.uniform(0, 2 * np.pi)
    cuadros = np.empty((t.size, p.alto, p.ancho), np.uint8)
    for k in range(t.size):
        escena = mundo.copy()
        for (x, y, transformada, frecuencias, n), dx in zip(recortes, torre[k]):
            corrido = _correr(transformada, frecuencias, dx, n)
            escena[y : y + corrido.shape[0], x : x + corrido.shape[1]] += corrido
        c, s = np.cos(cam_rot[k]), np.sin(cam_rot[k])
        giro = np.array([[c, -s], [s, c]])
        traslado = centro - giro @ centro + np.array([cam_dx[k], cam_dy[k]])
        m_cam = np.hstack([giro, traslado[:, None]])
        imagen = cv2.warpAffine(
            escena, m_cam, (p.ancho, p.alto), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        ganancia = 1.0 + p.cambio_brillo * np.sin(2 * np.pi * 0.23 * t[k] + fase_brillo)
        imagen = imagen * ganancia
        if p.ruido > 0:
            imagen = imagen + rng.normal(0.0, p.ruido, imagen.shape).astype(np.float32)
        cuadros[k] = np.clip(np.rint(imagen), 0, 255).astype(np.uint8)

    verdad = {
        "origen": "sintetico",
        "demo_data": True,
        "f_edificio_hz": p.f_edificio_hz,
        "f_camara_hz": p.f_camara_hz if p.modo_camara == "senoidal" else None,
        "modo_camara": p.modo_camara,
        "amortiguamiento": p.amortiguamiento,
        "golpes_s": [float(g) for g in golpes],
        "amplitud_golpes_px": [float(a) for a in amplitudes],
        "fps_nominal": p.fps,
        "cuadros_perdidos": perdidos,
        "zonas": {
            "pisos": [_zona(r, n=i + 1) for i, r in enumerate(rect_pisos)],
            "referencias": [_zona(r) for r in rect_refs],
        },
        # Desplazamiento horizontal verdadero de cada piso respecto a la mesa, por cuadro.
        "desplazamiento_pisos_px": torre,
        "camara": {"dx_px": cam_dx, "dy_px": cam_dy, "rot_rad": cam_rot},
        "parametros": p,
    }
    return VideoSintetico(cuadros=cuadros, tiempos_s=t, verdad=verdad)


def escribir_video(video: VideoSintetico, ruta) -> tuple[Path, Path]:
    """Escribe el `.mp4` y, junto a él, `<nombre>.tiempos.csv` (`cuadro,t_s`): el CSV manda."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    _, alto, ancho = video.cuadros.shape
    fps = float(video.verdad.get("fps_nominal", 30.0))
    escritor = cv2.VideoWriter(
        str(ruta), cv2.VideoWriter_fourcc(*"mp4v"), fps, (ancho, alto), isColor=False
    )
    if not escritor.isOpened():
        raise OSError(f"no se pudo abrir {ruta} para escribir el video")
    try:
        for cuadro in video.cuadros:
            escritor.write(cuadro)
    finally:
        escritor.release()
    ruta_csv = ruta.with_name(ruta.stem + ".tiempos.csv")
    with ruta_csv.open("w", newline="", encoding="utf-8") as archivo:
        filas = csv.writer(archivo)
        filas.writerow(["cuadro", "t_s"])
        for i, t in enumerate(video.tiempos_s):
            filas.writerow([i, f"{t:.6f}"])
    return ruta, ruta_csv
