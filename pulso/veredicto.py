"""Veredicto de la cámara: ¿se movió?, ¿se pudo quitar su movimiento? (IDEA.md §5, paso 3).

Tres decisiones, con los umbrales de `pulso.config`:

- `quieta`: las referencias se movieron menos que el ruido del seguimiento. No se corrige
  nada: la medición sale de la señal de los pisos tal cual.
- `compensada`: la cámara se movió, el ajuste de las referencias deja poco residuo y su
  movimiento no cae sobre la frecuencia de la torre. Se resta.
- `anulada`: el residuo es grande, o la cámara se mueve con amplitud comparable dentro de
  la banda de la torre. No hay forma de saber cuál de las dos se midió: la medición se
  rechaza y no entrega frecuencia.

Este módulo solo mide y decide; quien aplica la decisión es `pulso.medir`.
"""

from __future__ import annotations

import numpy as np
from scipy.interpolate import CubicSpline

from pulso import config
from pulso.espectro import frecuencia_dominante

QUIETA = "quieta"
COMPENSADA = "compensada"
ANULADA = "anulada"
DECISIONES = (QUIETA, COMPENSADA, ANULADA)
CAMPOS = ("movimiento_px", "rotacion_grados", "residuo_px", "f_camara_hz", "decision", "explicacion")


def _rms(x):
    x = np.asarray(x, float)
    return float(np.sqrt(np.mean((x - x.mean()) ** 2))) if x.size else 0.0


def amplitud_en_banda(serie, tiempos, banda_hz):
    """RMS (pixeles) de la parte de `serie` que cae entre `banda_hz[0]` y `banda_hz[1]`.

    La serie se lleva a una rejilla uniforme, se le quita la tendencia y se pondera con una
    ventana de Hann; la suma de potencia de la banda se devuelve como amplitud RMS.
    """
    x = np.asarray(serie, float)
    t = np.asarray(tiempos, float)
    if x.ndim != 1 or x.size != t.size or x.size < 16 or not np.isfinite(x).all():
        return None
    fs = 1.0 / float(np.median(np.diff(t)))
    rejilla = t[0] + np.arange(int(np.floor((t[-1] - t[0]) * fs)) + 1) / fs
    u = CubicSpline(t, x)(rejilla)
    n = u.size
    k = np.arange(n) - (n - 1) / 2.0
    u = u - u.mean() - (u * k).sum() / (k**2).sum() * k
    ventana = np.hanning(n)
    potencia = np.abs(np.fft.rfft(u * ventana)) ** 2
    f = np.fft.rfftfreq(n, 1.0 / fs)
    dentro = (f >= banda_hz[0]) & (f <= banda_hz[1])
    return float(np.sqrt(2.0 * potencia[dentro].sum() / (n * (ventana**2).sum())))


def observar(compensado, tiempos, banda=config.BANDA_HZ):
    """Cuánto se movió la cámara, a partir de lo que devuelve `pulso.compensacion.compensar`.

    Devuelve `movimiento_px` (RMS horizontal de las referencias), `rotacion_grados` (pico),
    `residuo_px` (mediana de lo que queda en las referencias tras el ajuste), `f_camara_hz`
    (pico del movimiento de la cámara dentro de `banda`, o None si está quieta o no hay un
    pico) y `quieta`.
    """
    traslacion = np.asarray(compensado["traslacion_px"], float)[:, 0]
    rotacion = np.degrees(np.asarray(compensado["rotacion_rad"], float))
    movimiento = _rms(traslacion)
    pico_rotacion = float(np.max(np.abs(rotacion - rotacion[0]))) if rotacion.size else 0.0
    quieta = movimiento < config.CAMARA_QUIETA_PX and pico_rotacion < config.CAMARA_QUIETA_GRADOS
    f_camara = None
    if not quieta:
        # Una cámara que solo gira casi no traslada las referencias: su frecuencia sale del giro.
        senal = traslacion if movimiento >= config.CAMARA_QUIETA_PX else rotacion
        try:
            f_camara = frecuencia_dominante(senal, tiempos, banda)
        except ValueError:
            f_camara = None
    return {
        "movimiento_px": movimiento,
        "rotacion_grados": pico_rotacion,
        "residuo_px": float(np.median(compensado["residuo_px"])),
        "f_camara_hz": f_camara,
        "quieta": bool(quieta),
    }


def frecuencia_candidata(estimado):
    """Dónde está (o parece estar) la torre, y con qué resolución se midió.

    `estimado` es lo que devuelve `pulso.espectro.estimar_f0`. Devuelve `(f_hz, ancho_hz)`:
    la frecuencia reportada, o la mediana de los golpes con pico si no se reportó ninguna, y
    el medio ancho de la banda en la que una vibración de la cámara no se distingue de ella
    (frecuencia / ciclos útiles, con piso en `SEPARACION_MINIMA_CAMARA_HZ`). `(None, None)`
    si ningún golpe dio un pico.
    """
    golpes = [g for g in estimado.get("golpes", []) if g.get("f_hz") is not None]
    validos = [g for g in golpes if g.get("valido")] or golpes
    f = estimado.get("f0_hz")
    if f is None:
        if not validos:
            return None, None
        f = float(np.median([g["f_hz"] for g in validos]))
    ciclos = [g["ciclos"] for g in validos if g.get("ciclos")]
    resolucion = f / float(np.median(ciclos)) if ciclos else 0.0
    return float(f), max(config.SEPARACION_MINIMA_CAMARA_HZ, resolucion)


def comparar(crudo_px, compensado_px, tiempos, f_torre_hz, ancho_hz):
    """Compara cámara y torre dentro de la banda de la torre, sobre un piso (el más alto).

    `crudo_px` es el movimiento del piso sin compensar y `compensado_px` el mismo ya sin
    cámara: su diferencia es lo que la cámara le metió a ese piso. Devuelve las dos
    amplitudes RMS en `f_torre_hz ± ancho_hz`, su `razon` y si `no_se_separan`.
    """
    crudo = np.asarray(crudo_px, float)
    compensado = np.asarray(compensado_px, float)
    banda = (max(0.0, f_torre_hz - ancho_hz), f_torre_hz + ancho_hz)
    de_camara = amplitud_en_banda(crudo - compensado, tiempos, banda)
    de_torre = amplitud_en_banda(compensado, tiempos, banda)
    if de_camara is None or de_torre is None:
        return {"banda_hz": banda, "amplitud_camara_px": None, "amplitud_torre_px": None,
                "razon": None, "no_se_separan": False}
    razon = de_camara / de_torre if de_torre > 0 else float("inf")
    # Por debajo del ruido del seguimiento la «cámara» de la banda es ruido contra ruido.
    no_se_separan = de_camara >= config.CAMARA_QUIETA_PX and razon >= config.RAZON_CAMARA_COMPARABLE
    return {
        "banda_hz": banda,
        "amplitud_camara_px": de_camara,
        "amplitud_torre_px": de_torre,
        "razon": float(razon),
        "no_se_separan": bool(no_se_separan),
    }


def _hz(valor):
    return f"{valor:.1f} Hz"


def veredicto(observado, comparado=None):
    """El bloque `camara` del contrato y, si la medición se anula, su motivo de rechazo.

    Devuelve `(bloque, motivo)`; `motivo` es None salvo en `anulada`.
    """
    movimiento = observado["movimiento_px"]
    residuo = observado["residuo_px"]
    f_camara = observado["f_camara_hz"]
    motivo = None
    if residuo > config.RESIDUO_MAXIMO_PX:
        decision = ANULADA
        motivo = (
            f"el movimiento de la cámara no se pudo quitar bien (residuo de {residuo:.2f} px en las "
            "referencias): marque referencias sobre la mesa, fuera de la plataforma que tiembla, y "
            "evite sombras que se muevan"
        )
        explicacion = (
            f"No se pudo quitar el movimiento de la cámara: tras compensar quedan {residuo:.2f} px "
            f"en las referencias (el máximo es {config.RESIDUO_MAXIMO_PX:g} px). Medición anulada."
        )
    elif observado["quieta"]:
        decision = QUIETA
        explicacion = (
            f"La cámara no se movió: las referencias se movieron {movimiento:.3f} px, por debajo "
            f"del ruido del seguimiento ({config.CAMARA_QUIETA_PX:g} px). No se corrigió nada."
        )
    elif comparado is not None and comparado["no_se_separan"]:
        decision = ANULADA
        bajo, alto = comparado["banda_hz"]
        donde = (
            f"vibró a {_hz(f_camara)}"
            if f_camara is not None and bajo <= f_camara <= alto
            else f"vibró entre {bajo:.1f} y {_hz(alto)}"
        )
        motivo = (
            f"la cámara {donde}, casi a la misma frecuencia que la torre y con una amplitud "
            "comparable: no se puede saber cuál de las dos se midió. Fije la cámara (trípode o "
            "apoyo firme, sin tocar la mesa) y repita la medición"
        )
        explicacion = (
            f"No se pudo separar el movimiento de la cámara del de la torre: la cámara {donde}, "
            f"dentro de la banda de la torre, con {comparado['razon']:.1f} veces su amplitud. "
            "Medición anulada."
        )
    else:
        decision = COMPENSADA
        ritmo = f" a {_hz(f_camara)}" if f_camara is not None else ""
        explicacion = (
            f"La cámara se movió {movimiento:.2f} px{ritmo} y se corrigió: tras restar su "
            f"movimiento quedan {residuo:.2f} px en las referencias."
        )
    bloque = {
        "movimiento_px": round(movimiento, 4),
        "rotacion_grados": round(observado["rotacion_grados"], 4),
        "residuo_px": round(residuo, 4),
        "f_camara_hz": None if f_camara is None else round(float(f_camara), 3),
        "decision": decision,
        "explicacion": explicacion,
    }
    return bloque, motivo
