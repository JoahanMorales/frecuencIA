"""Frecuencia natural a partir de golpes: vibración libre amortiguada, con incertidumbre.

Un pulso son varios golpecitos (IDEA.md §5, pasos 4 a 6). De cada golpe se analiza el
mismo tramo de la caída y se estima una frecuencia; `f0_hz` es la mediana entre golpes y
`incertidumbre_hz` su dispersión. Las series llegan en pixeles con sus tiempos reales
(irregulares); aquí se remuestrean a una rejilla uniforme.
"""

from __future__ import annotations

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.signal import find_peaks

from pulso import config

_NFFT = 4096


# --------------------------------------------------------------------------- rejilla

def _series_2d(series) -> np.ndarray:
    x = np.asarray(series, dtype=float)
    if x.ndim == 1:
        x = x[None, :]
    if x.ndim != 2:
        raise ValueError("las series deben ser un arreglo de 1 o 2 dimensiones (serie × cuadro)")
    return x


def _remuestrear(series, tiempos):
    """Lleva las series a una rejilla uniforme. Devuelve (series, fs, fps_real, t0)."""
    x = _series_2d(series)
    t = np.asarray(tiempos, dtype=float)
    if t.ndim != 1 or t.size != x.shape[1]:
        raise ValueError("`tiempos` debe traer un instante por cuadro")
    if t.size < 16:
        raise ValueError("se necesitan al menos 16 cuadros para estimar una frecuencia")
    dt = np.diff(t)
    if np.any(dt <= 0):
        raise ValueError("los tiempos de los cuadros deben ser estrictamente crecientes")
    # fps_real cuenta los cuadros que de verdad llegaron; la rejilla usa el paso típico
    # para no perder banda cuando faltan cuadros.
    fps_real = (t.size - 1) / (t[-1] - t[0])
    fs = 1.0 / float(np.median(dt))
    rejilla = t[0] + np.arange(int(np.floor((t[-1] - t[0]) * fs)) + 1) / fs
    uniforme = CubicSpline(t, x, axis=1)(rejilla)
    return uniforme, fs, fps_real, float(t[0])


def _banda_efectiva(banda, fps_real, f_base_hz=None):
    """Banda total (acotada por Nyquist) y banda de búsqueda (acotada por la línea base)."""
    nyquist = fps_real / 2.0
    bajo, alto = float(banda[0]), min(float(banda[1]), nyquist)
    if not 0 <= bajo < alto:
        raise ValueError("la banda no deja frecuencias que buscar con estos cuadros por segundo")
    total = (bajo, alto)
    if f_base_hz is None:
        return total, total
    f_base = float(f_base_hz)
    if f_base <= 0:
        raise ValueError("f_base_hz debe ser positiva")
    b_bajo, b_alto = config.RANGO_BASE[0] * f_base, min(config.RANGO_BASE[1] * f_base, nyquist)
    if b_bajo >= b_alto:
        raise ValueError(
            "la línea base queda fuera de lo que estos cuadros por segundo permiten medir"
        )
    return total, (b_bajo, b_alto)


# ------------------------------------------------------------------------ envolvente

def _envolvente(x, fs, banda):
    """Amplitud instantánea conjunta de las series dentro de `banda` (señal analítica)."""
    n = x.shape[1]
    f = np.fft.fftfreq(n, 1.0 / fs)
    # Bordes suaves para que el filtro no deje oscilaciones alrededor de cada golpe.
    borde = max(0.15, 0.1 * (banda[1] - banda[0]))
    subida = np.clip((f - (banda[0] - borde)) / borde, 0, 1)
    bajada = np.clip(((banda[1] + borde) - f) / borde, 0, 1)
    filtro = np.sin(0.5 * np.pi * subida) ** 2 * np.sin(0.5 * np.pi * bajada) ** 2
    analitica = np.fft.ifft(np.fft.fft(x - x.mean(axis=1, keepdims=True), axis=1) * 2 * filtro, axis=1)
    env = np.sqrt((np.abs(analitica) ** 2).sum(axis=0))
    ancho = max(3, round(0.2 * fs) | 1)
    nucleo = np.hanning(ancho + 2)[1:-1]
    relleno = np.pad(env, ancho // 2, mode="reflect")
    return np.convolve(relleno, nucleo / nucleo.sum(), mode="valid")


def _inicios(env, fs):
    """Índices (inicio, pico) de cada golpe: picos de la envolvente por umbral de amplitud."""
    if env.size == 0 or not np.isfinite(env).all() or env.max() <= 0:
        return []
    umbral = config.UMBRAL_GOLPE * float(env.max())
    separacion = max(1, round(config.SEPARACION_GOLPES_S * fs))
    picos, _ = find_peaks(env, height=umbral, prominence=umbral, distance=separacion)
    golpes = []
    anterior = 0
    for p in picos:
        valle = anterior + int(np.argmin(env[anterior : p + 1]))
        nivel = env[valle] + 0.25 * (env[p] - env[valle])
        bajo = np.nonzero(env[valle : p + 1] <= nivel)[0]
        golpes.append((valle + int(bajo[-1]), int(p)))
        anterior = int(p)
    return golpes


def detectar_golpes(senal, tiempos, banda=config.BANDA_HZ):
    """Instantes (s) en que empieza cada golpe, por umbral de amplitud de la envolvente.

    `senal` es una serie o varias (serie × cuadro). Un golpe es una subida de la envolvente
    de al menos `config.UMBRAL_GOLPE` del pico mayor. Con ruido puro también devuelve
    candidatos: quien decide si un golpe vale es `estimar_f_golpe`.
    """
    x, fs, fps_real, t0 = _remuestrear(senal, tiempos)
    total, _ = _banda_efectiva(banda, fps_real)
    env = _envolvente(x, fs, total)
    return [t0 + i / fs for i, _ in _inicios(env, fs)]


# -------------------------------------------------------------------------- espectro

def _potencia_normalizada(tramo, fs, total):
    """Suma de los espectros de potencia de cada serie, cada uno normalizado en la banda."""
    n = tramo.shape[1]
    k = np.arange(n) - (n - 1) / 2.0
    pendiente = (tramo * k).sum(axis=1, keepdims=True) / (k**2).sum()
    sin_tendencia = tramo - tramo.mean(axis=1, keepdims=True) - pendiente * k
    nfft = max(_NFFT, int(2 ** np.ceil(np.log2(8 * n))))
    potencia = np.abs(np.fft.rfft(sin_tendencia * np.hanning(n), nfft, axis=1)) ** 2
    f = np.fft.rfftfreq(nfft, 1.0 / fs)
    en_banda = (f >= total[0]) & (f <= total[1])
    f, potencia = f[en_banda], potencia[:, en_banda]
    energia = potencia.sum(axis=1, keepdims=True)
    suma = (potencia / np.where(energia > 0, energia, 1.0)).sum(axis=0)
    return f, suma


def _pico(f, potencia, rango):
    """Máximo local más alto dentro de `rango`, interpolado sobre la magnitud logarítmica."""
    dentro = np.nonzero((f >= rango[0]) & (f <= rango[1]))[0]
    dentro = dentro[(dentro > 0) & (dentro < f.size - 1)]
    if dentro.size == 0:
        return None
    locales = dentro[(potencia[dentro] >= potencia[dentro - 1]) & (potencia[dentro] > potencia[dentro + 1])]
    if locales.size == 0:
        return None
    i = int(locales[np.argmax(potencia[locales])])
    if potencia[i] <= 0:
        return None
    a, b, c = np.log(np.maximum(potencia[i - 1 : i + 2], 1e-300))
    curvatura = a - 2 * b + c
    corrimiento = 0.5 * (a - c) / curvatura if curvatura < 0 else 0.0
    return float(f[i] + corrimiento * (f[1] - f[0])), float(potencia[i])


def _tramo_de_caida(env, i_pico, i_fin, pico):
    """Índices del tramo de la caída entre `config.TRAMO_ALTO` y `config.TRAMO_BAJO` del pico.

    Los cruces directos de la envolvente bailan con el ruido, así que se ajusta una recta
    al logaritmo de la envolvente entre ambos cruces y los límites salen de la recta.
    """
    alto, bajo = config.TRAMO_ALTO * pico, config.TRAMO_BAJO * pico
    cruce = np.nonzero(env[i_pico:i_fin] <= alto)[0]
    i_a = i_pico + int(cruce[0]) if cruce.size else i_fin
    cruce = np.nonzero(env[i_a:i_fin] <= bajo)[0]
    i_b = i_a + int(cruce[0]) if cruce.size else i_fin
    if i_b - i_a >= 4 and np.all(env[i_a:i_b] > 0):
        k = np.arange(i_a, i_b)
        pendiente, ordenada = np.polyfit(k, np.log(env[i_a:i_b]), 1)
        if pendiente < 0:
            i_a = int(np.ceil((np.log(alto) - ordenada) / pendiente))
            i_b = int(np.floor((np.log(bajo) - ordenada) / pendiente)) + 1
            i_a = int(np.clip(i_a, i_pico, i_fin))
            i_b = int(np.clip(i_b, i_a, i_fin))
    return i_a, i_b


def _decae(env, i_pico, i_fin, pico):
    """True si la recta ajustada al logaritmo de la envolvente (desde el pico) baja de
    `config.CAIDA_MINIMA_GOLPE` del pico antes de `i_fin`."""
    tramo = env[i_pico:i_fin]
    if tramo.size < 4 or np.any(tramo <= 0):
        return True
    pendiente, ordenada = np.polyfit(np.arange(tramo.size), np.log(tramo), 1)
    return bool(ordenada + pendiente * (tramo.size - 1) <= np.log(config.CAIDA_MINIMA_GOLPE * pico))


def _analizar_golpe(x, env, fs, t0, i_inicio, i_fin, total, busqueda):
    """Frecuencia de un golpe en el tramo de la caída de `config.TRAMO_ALTO` a `config.TRAMO_BAJO` del pico."""
    golpe = {
        "inicio_s": t0 + i_inicio / fs,
        "f_hz": None,
        "ciclos": 0.0,
        "prominencia_db": None,
        "pico_global_hz": None,
        "amplitud_px": None,
        "tramo_s": None,
        "valido": False,
        "motivo": None,
    }
    i_fin = min(int(i_fin), env.size)
    if i_fin - i_inicio < 4:
        golpe["motivo"] = "el golpe quedó al final de la ventana"
        return golpe, None
    i_pico = i_inicio + int(np.argmax(env[i_inicio:i_fin]))
    pico = float(env[i_pico])
    golpe["amplitud_px"] = pico
    if pico <= 0:
        golpe["motivo"] = "sin movimiento"
        return golpe, None
    i_a, i_b = _tramo_de_caida(env, i_pico, i_fin, pico)
    if not _decae(env, i_pico, i_fin, pico):
        # La caída ajustada no llega a CAIDA_MINIMA_GOLPE del pico antes del golpe siguiente:
        # una oscilación estable (la cámara), no una torre golpeada.
        golpe["motivo"] = (
            f"la oscilación no decae (no baja del {config.CAIDA_MINIMA_GOLPE:.0%} del pico antes del "
            "golpe siguiente): sostenga la cámara firme y dé golpecitos claros"
        )
        return golpe, None
    i_a = max(i_a, i_inicio + int(np.ceil(config.ESPERA_TRAS_GOLPE_S * fs)))
    golpe["tramo_s"] = (t0 + i_a / fs, t0 + i_b / fs)
    if i_b - i_a < 8:
        golpe["motivo"] = (
            f"la oscilación se apagó antes de poder medirla (menos de {config.CICLOS_MINIMOS:g} ciclos útiles)"
        )
        return golpe, None

    f, potencia = _potencia_normalizada(x[:, i_a:i_b], fs, total)
    encontrado = _pico(f, potencia, busqueda)
    if encontrado is None:
        golpe["motivo"] = "sin un pico dentro del rango de búsqueda"
        return golpe, (f, potencia)
    f_pico, p_pico = encontrado
    mediana = float(np.median(potencia))
    prominencia_db = 10 * np.log10(p_pico / mediana) if mediana > 0 else np.inf
    global_ = _pico(f, potencia, total)
    golpe.update(
        f_hz=f_pico,
        ciclos=float(f_pico * (i_b - i_a) / fs),
        prominencia_db=float(prominencia_db),
        pico_global_hz=global_[0] if global_ else f_pico,
    )
    # Una caída completa (llega a TRAMO_BAJO antes del golpe siguiente) basta con
    # CICLOS_MINIMOS; un tramo que se corta sin decaer pide CICLOS_SIN_CAIDA, porque una
    # oscilación estable de la cámara también da tramos cortos que no decaen (PU-029).
    completo = i_b < i_fin
    minimos = config.CICLOS_MINIMOS if completo else config.CICLOS_SIN_CAIDA
    if golpe["ciclos"] < minimos:
        golpe["motivo"] = (
            f"menos de {minimos:g} ciclos útiles: la oscilación se apaga muy rápido"
            if completo
            else f"menos de {minimos:g} ciclos útiles antes del golpe siguiente: deje oscilar la torre"
        )
    elif prominencia_db < config.PROMINENCIA_MINIMA_DB:
        golpe["motivo"] = "pico poco prominente: no se distingue del ruido"
    else:
        golpe["valido"] = True
    return golpe, (f, potencia)


def estimar_f_golpe(series, tiempos, inicio_s, fin_s=None, banda=config.BANDA_HZ, f_base_hz=None):
    """Frecuencia de un solo golpe que empieza en `inicio_s` (y termina antes de `fin_s`).

    Analiza desde 0.1 s después del golpe el tramo de la caída del 90 % al 10 % del pico:
    rejilla uniforme, sin tendencia, ventana de Hann, FFT con relleno de ceros y pico
    interpolado sobre la magnitud logarítmica de la suma de los espectros de potencia
    normalizados de todas las series. Devuelve `f_hz`, `ciclos`, `prominencia_db`,
    `tramo_s`, `valido` y `motivo`.
    """
    x, fs, fps_real, t0 = _remuestrear(series, tiempos)
    total, busqueda = _banda_efectiva(banda, fps_real, f_base_hz)
    env = _envolvente(x, fs, busqueda)
    i_inicio = int(np.clip(round((inicio_s - t0) * fs), 0, env.size - 1))
    i_fin = env.size if fin_s is None else int(np.clip(round((fin_s - t0) * fs), 0, env.size))
    golpe, _ = _analizar_golpe(x, env, fs, t0, i_inicio, i_fin, total, busqueda)
    return golpe


def espectro_potencia(series, tiempos, banda=config.BANDA_HZ):
    """Espectro de toda la ventana (no por golpes): suma normalizada de las series.

    Sirve para la señal cruda, donde manda el movimiento continuo de la cámara.
    Devuelve (frecuencias_hz, potencia) dentro de la banda acotada por Nyquist.
    """
    x, fs, fps_real, _ = _remuestrear(series, tiempos)
    total, _ = _banda_efectiva(banda, fps_real)
    return _potencia_normalizada(x, fs, total)


def frecuencia_dominante(series, tiempos, banda=config.BANDA_HZ):
    """Frecuencia (Hz) del pico mayor de toda la ventana, o None si no hay un pico."""
    f, potencia = espectro_potencia(series, tiempos, banda)
    encontrado = _pico(f, potencia, (f[0], f[-1]))
    return None if encontrado is None else encontrado[0]


# ------------------------------------------------------------------------------- f0

def _calidad(prominencias_db, validos, fuera_de_rango):
    if not prominencias_db:
        return 0.0
    tramo = config.PROMINENCIA_REFERENCIA_DB - config.PROMINENCIA_MINIMA_DB
    relativa = (float(np.median(prominencias_db)) - config.PROMINENCIA_MINIMA_DB) / tramo
    calidad = float(np.clip(config.CALIDAD_MINIMA + (1 - config.CALIDAD_MINIMA) * relativa, 0, 1))
    if fuera_de_rango:
        calidad *= config.FACTOR_PICO_FUERA_DE_RANGO
    if validos < config.GOLPES_MINIMOS:
        # Sin golpes suficientes la calidad nunca alcanza el umbral de aceptación.
        calidad = min(calidad, 0.9 * config.CALIDAD_MINIMA * validos / config.GOLPES_MINIMOS)
    return round(calidad, 3)


def _motivo(golpes, validos, calidad=None, dispersion=None):
    if dispersion is not None:
        return (
            f"los golpes no concuerdan entre sí (dispersión de {dispersion:.0%}, máximo "
            f"{config.DISPERSION_MAXIMA:.0%}); repita con golpecitos claros y separados"
        )
    if calidad is not None:
        return (
            f"calidad {calidad:.2f}, menor que {config.CALIDAD_MINIMA:g}: el pico no se distingue lo "
            "suficiente; repita con golpecitos claros y separados"
        )
    if not golpes:
        return (
            "no se detectaron golpes: dé golpecitos más firmes y deje que la torre oscile sola"
        )
    cuenta = (
        f"{validos} de {len(golpes)} golpes sirvieron (se necesitan {config.GOLPES_MINIMOS})"
    )
    fallidos = [g for g in golpes if not g["valido"]]
    if not fallidos:
        return f"{cuenta}: dé al menos {config.GOLPES_MINIMOS} golpecitos dentro de la ventana"
    cortos = [g for g in fallidos if g["f_hz"] is None or g["ciclos"] < config.CICLOS_MINIMOS]
    if 2 * len(cortos) >= len(fallidos):
        return (
            f"{cuenta}: menos de {config.CICLOS_MINIMOS:g} ciclos útiles por golpe; "
            "deje que la torre oscile sola entre un golpe y otro"
        )
    return f"{cuenta}: el pico no se distingue del ruido; repita con golpecitos claros y separados"


def estimar_f0(series, tiempos, banda=config.BANDA_HZ, f_base_hz=None):
    """Frecuencia natural de un pulso de varios golpes, con su incertidumbre.

    `series`: movimiento relativo de cada piso (serie × cuadro, en pixeles); `tiempos`: el
    instante real de cada cuadro. Sin `f_base_hz` busca en toda la banda (nunca más allá de
    la mitad de los cuadros por segundo reales); con ella, entre 0.5·f_base y 1.15·f_base.

    Devuelve un diccionario con `f0_hz` (mediana entre golpes válidos), `incertidumbre_hz`
    (desviación estándar entre golpes, con piso), `golpes_validos`, `calidad` (0 a 1),
    `pico_fuera_de_rango`, `suficiente`, `motivo`, el detalle de cada golpe y el `espectro`.
    Con menos golpes válidos que `config.GOLPES_MINIMOS` no reporta frecuencia: `f0_hz` e
    `incertidumbre_hz` son None.
    """
    x, fs, fps_real, t0 = _remuestrear(series, tiempos)
    total, busqueda = _banda_efectiva(banda, fps_real, f_base_hz)
    env = _envolvente(x, fs, busqueda)
    inicios = _inicios(env, fs)

    golpes, espectros = [], []
    for k, (i_inicio, _) in enumerate(inicios):
        i_fin = inicios[k + 1][0] if k + 1 < len(inicios) else env.size
        golpe, espectro = _analizar_golpe(x, env, fs, t0, i_inicio, i_fin, total, busqueda)
        golpes.append(golpe)
        if espectro is not None:
            espectros.append((golpe["valido"], espectro))

    validos = [g for g in golpes if g["valido"]]
    con_pico = validos or [g for g in golpes if g["prominencia_db"] is not None]
    globales = [g["pico_global_hz"] for g in con_pico if g["pico_global_hz"] is not None]
    pico_global = float(np.median(globales)) if globales else None
    fuera = bool(
        f_base_hz is not None
        and pico_global is not None
        and not (busqueda[0] <= pico_global <= busqueda[1])
    )

    calidad = _calidad([g["prominencia_db"] for g in con_pico], len(validos), fuera)
    # Una calidad bajo el umbral nunca es suficiente: sin esto, una senoide estable de la
    # cámara podía dar una frecuencia falsa con `suficiente=True` (revisión de PU-004).
    golpes_suficientes = len(validos) >= config.GOLPES_MINIMOS
    suficiente = golpes_suficientes and calidad >= config.CALIDAD_MINIMA

    f0 = incertidumbre = dispersion = None
    if suficiente:
        medidas = np.array([g["f_hz"] for g in validos])
        f0 = float(np.median(medidas))
        desviacion = float(np.std(medidas, ddof=1))
        incertidumbre = max(desviacion, config.PISO_INCERTIDUMBRE_HZ)
        if desviacion > config.DISPERSION_MAXIMA * f0:
            dispersion = desviacion / f0
            suficiente = False
            f0 = incertidumbre = None

    # Espectro para mostrar: promedio de los golpes válidos (o de los candidatos, si no hay);
    # sin candidatos, el de toda la ventana.
    elegidos = [e for ok, e in espectros if ok] or [e for _, e in espectros]
    if elegidos and all(e[0].size == elegidos[0][0].size for e in elegidos):
        frecuencias = elegidos[0][0]
        potencia = np.mean([e[1] for e in elegidos], axis=0)
    else:
        frecuencias, potencia = _potencia_normalizada(x, fs, total)
    maximo = float(potencia.max())
    potencia = potencia / maximo if maximo > 0 else potencia

    return {
        "f0_hz": f0,
        "incertidumbre_hz": incertidumbre,
        "golpes_validos": len(validos),
        "golpes_detectados": len(golpes),
        "calidad": calidad,
        "suficiente": suficiente,
        "motivo": None
        if suficiente
        else _motivo(
            golpes,
            len(validos),
            calidad if golpes_suficientes else None,
            dispersion,
        ),
        "pico_global_hz": pico_global,
        "pico_fuera_de_rango": fuera,
        "banda_hz": busqueda,
        "fps_real": float(fps_real),
        "golpes": golpes,
        "espectro": {"frecuencias_hz": frecuencias.tolist(), "potencia": potencia.tolist()},
    }
