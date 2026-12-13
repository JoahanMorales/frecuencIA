"""De un video a una medición completa, con calidad y motivo de rechazo (IDEA.md §5, pasos 1 a 6).

Une las piezas del motor: captura de cuadros con su tiempo real, seguimiento por zonas,
compensación de la cámara, movimiento relativo entre pisos y frecuencia por golpes. Devuelve
un diccionario con los campos de `Medicion` de `docs/CONTRATO.md` (sin `id`, `edificio_id`,
`tomada_en`, `origen` ni `evento_id`: los pone quien la guarda). Que la cámara se mueva no es
motivo de rechazo; que no se pueda compensar, sí.

Cada medición lleva además el bloque `camara` (`pulso.veredicto`): cuánto se movió la cámara y
qué se decidió. `quieta`: no se corrige nada, la frecuencia sale de los pisos tal cual.
`compensada`: se resta el movimiento de la cámara. `anulada`: no se pudo separar de la torre;
la medición se rechaza y no entrega ninguna frecuencia.
"""

from __future__ import annotations

import numpy as np

from pulso import config, veredicto
from pulso.compensacion import ReferenciasInsuficientes, compensar, relativo_entre_pisos
from pulso.espectro import detectar_golpes, espectro_potencia, estimar_f0, frecuencia_dominante
from pulso.seguimiento import FRACCION_MAXIMA_PERDIDA, seguir
from pulso.zonas import comprobar_cantidades, validar

# El umbral vive en `pulso.config`; este nombre se conserva para quien ya lo importaba.
RESIDUO_MAXIMO_PX = config.RESIDUO_MAXIMO_PX
# El espectro que se entrega al contrato nunca pasa de este número de puntos.
PUNTOS_ESPECTRO = 256
# Cada cuántos cuadros se avisa a `al_progreso`.
CUADROS_POR_AVISO = 5
_CUADROS_MINIMOS = 16


def _vacia(motivo, **medidas):
    """Una medición rechazada antes de estimar nada: sin frecuencia, con su motivo."""
    resultado = {
        "f0_hz": None,
        "incertidumbre_hz": None,
        "calidad": 0.0,
        "golpes_validos": 0,
        "aceptada": False,
        "motivo_rechazo": motivo,
        "f0_cruda_hz": None,
        "fps_real": None,
        "jitter_ms": None,
        "duracion_s": None,
        "por_piso": [],
        "espectro": None,
        # Sin compensación no hay veredicto de la cámara: no medido, no «quieta».
        "camara": None,
    }
    resultado.update(medidas)
    return resultado


def _ritmo(tiempos):
    """fps_real, jitter_ms, hueco máximo (ms) y duración, medidos sobre los tiempos reales."""
    if tiempos.size < 2 or tiempos[-1] <= tiempos[0]:
        return None, None, None, 0.0
    dt = np.diff(tiempos)
    return (
        float((tiempos.size - 1) / (tiempos[-1] - tiempos[0])),
        float(np.std(dt) * 1000.0),
        float(np.max(dt) * 1000.0),
        float(tiempos[-1] - tiempos[0]),
    )


def _numero(valor, decimales):
    return None if valor is None or not np.isfinite(valor) else round(float(valor), decimales)


def _reducir(frecuencias, *series, maximo=PUNTOS_ESPECTRO):
    """Reduce a `maximo` puntos o menos conservando los picos (máximo de cada grupo), normalizado a 1."""
    f = np.asarray(frecuencias, float)
    ys = [np.asarray(s, float) for s in series]
    if f.size > maximo:
        cortes = np.linspace(0, f.size, maximo + 1).astype(int)
        f = np.array([f[a:b].mean() for a, b in zip(cortes[:-1], cortes[1:])])
        ys = [np.array([y[a:b].max() for a, b in zip(cortes[:-1], cortes[1:])]) for y in ys]
    salida = []
    for y in ys:
        pico = float(y.max()) if y.size else 0.0
        salida.append([round(float(v), 4) for v in (y / pico if pico > 0 else y)])
    return [round(float(v), 4) for v in f], salida


class _Avance:
    """Cálculo ligero para la vista en vivo: compara cada cuadro con el primero, sin guardar historia."""

    def __init__(self, zonas, primero, alto_cuadro):
        self.zonas = zonas
        self.primero = primero
        self.t = []
        self.relativo = []
        self.golpes = 0

    def _desplazamientos(self, cuadro):
        seguimiento = seguir(np.stack([self.primero, cuadro]), self.zonas)
        cruda = seguimiento["pisos"][-1]["desplazamiento_x_px"]
        try:
            pisos = compensar(seguimiento)["pisos_px"][:, -1]
        except (ReferenciasInsuficientes, ValueError):
            pisos = np.full(len(seguimiento["pisos"]), np.nan)
        cruda = np.asarray(cruda, float)
        return pisos, float(cruda[-1]) if cruda.size else float("nan")

    def avisar(self, cuadro, t_s, duracion_s):
        pisos, cruda = self._desplazamientos(cuadro)
        self.t.append(t_s)
        self.relativo.append(relativo_entre_pisos(pisos[:, None])[:, 0])
        matriz = np.array(self.relativo).T
        if matriz.shape[1] >= _CUADROS_MINIMOS and np.isfinite(matriz).all():
            try:
                self.golpes = len(detectar_golpes(matriz, np.array(self.t)))
            except ValueError:
                pass
        return {
            "t_s": round(float(t_s), 3),
            "por_piso_px": [_numero(v, 4) for v in pisos],
            "cruda_px": _numero(cruda, 4),
            "golpes_detectados": int(self.golpes),
            "restante_s": round(max(0.0, float(duracion_s) - float(t_s)), 3),
        }


def _leer(fuente, duracion_s, zonas, al_progreso):
    """Lee cuadros hasta `duracion_s` (por el tiempo real de cada cuadro). Devuelve (cuadros, tiempos)."""
    if hasattr(fuente, "cuadros") and hasattr(fuente, "tiempos_s"):  # un VideoSintetico
        fuente = zip(fuente.cuadros, fuente.tiempos_s)
    cuadros, tiempos = [], []
    avance = None
    try:
        for cuadro, t in fuente:
            if tiempos and t - tiempos[0] > duracion_s:
                break
            cuadros.append(np.asarray(cuadro))
            tiempos.append(float(t))
            if len(cuadros) == 1:
                validar(zonas, cuadros[0].shape[1], cuadros[0].shape[0])
                if al_progreso is not None:
                    avance = _Avance(zonas, cuadros[0], cuadros[0].shape[0])
            elif al_progreso is not None and len(cuadros) % CUADROS_POR_AVISO == 0:
                al_progreso(avance.avisar(cuadros[-1], tiempos[-1] - tiempos[0], duracion_s))
    finally:
        cerrar = getattr(fuente, "cerrar", None)
        if callable(cerrar):
            cerrar()
    return cuadros, np.asarray(tiempos, float)


def medir(fuente, zonas, duracion_s=20, banda=(0.5, 12), f_base_hz=None, al_progreso=None):
    """Mide la frecuencia natural de la torre.

    `fuente`: lo que entrega `pulso.captura.abrir_fuente` (se itera como pares
    `(cuadro_gris, t_segundos)`), una lista de esos pares o un `VideoSintetico`. `zonas`: las
    del contrato. `f_base_hz`: la línea base del edificio, si ya existe (limita la búsqueda
    entre 0.5 y 1.15 veces esa frecuencia). `al_progreso(avance)` recibe cada pocos cuadros
    `{t_s, por_piso_px, cruda_px, golpes_detectados, restante_s}`.

    Lanza `ValueError` (en español) si las zonas no son válidas para el cuadro. Una medición
    que no sirve no lanza: vuelve con `aceptada: False` y `motivo_rechazo` que dice qué hacer.
    """
    comprobar_cantidades(zonas)
    cuadros, tiempos = _leer(fuente, float(duracion_s), zonas, al_progreso)
    fps_real, jitter_ms, hueco_ms, duracion = _ritmo(tiempos)
    medidas = {
        "fps_real": _numero(fps_real, 2),
        "jitter_ms": _numero(jitter_ms, 2),
        "duracion_s": _numero(duracion, 2),
    }
    if len(cuadros) < _CUADROS_MINIMOS:
        return _vacia(
            f"llegaron {len(cuadros)} cuadros y se necesitan al menos {_CUADROS_MINIMOS}: "
            "revise la cámara o el archivo y repita la medición",
            **medidas,
        )
    if fps_real < config.FPS_MINIMO:
        return _vacia(
            f"la cámara entrega {fps_real:.1f} cuadros por segundo y se necesitan al menos "
            f"{config.FPS_MINIMO:g}: use más luz con exposición fija, o una cámara más rápida",
            **medidas,
        )
    if hueco_ms > config.HUECO_MAXIMO_S * 1000:
        return _vacia(
            f"hay huecos de {hueco_ms:.0f} ms entre cuadros (el máximo es "
            f"{config.HUECO_MAXIMO_S * 1000:.0f} ms): cierre otros programas y repita la medición",
            **medidas,
        )

    seguimiento = seguir(np.stack(cuadros), zonas)
    del cuadros
    return _desde_seguimiento(seguimiento, tiempos, banda, f_base_hz, medidas)


def medir_seguimiento(seguimiento, tiempos, banda=(0.5, 12), f_base_hz=None):
    """De un seguimiento ya hecho (`pulso.seguimiento.seguir`) a la medición.

    Es la segunda mitad de `medir`, sin leer cuadros: compensación, veredicto de la cámara y
    frecuencia. Sirve a un nodo que hace su propio seguimiento y a las pruebas por series.
    """
    tiempos = np.asarray(tiempos, float)
    fps_real, jitter_ms, _, duracion = _ritmo(tiempos)
    medidas = {
        "fps_real": _numero(fps_real, 2),
        "jitter_ms": _numero(jitter_ms, 2),
        "duracion_s": _numero(duracion, 2),
    }
    return _desde_seguimiento(seguimiento, tiempos, banda, f_base_hz, medidas)


def _desde_seguimiento(seguimiento, tiempos, banda, f_base_hz, medidas):
    todas = seguimiento["pisos"] + seguimiento["referencias"]
    iniciales = sum(z["puntos_iniciales"] for z in todas)
    sobrevivientes = sum(z["puntos_sobrevivientes"] for z in todas)
    perdida = 1.0 - sobrevivientes / iniciales if iniciales else 1.0
    pisos_perdidos = [i + 1 for i, z in enumerate(seguimiento["pisos"]) if z["perdida"]]
    if pisos_perdidos or perdida > FRACCION_MAXIMA_PERDIDA:
        detalle = next((z["motivo"] for z in todas if z["perdida"] and z.get("motivo")), None)
        return _vacia(
            f"se perdió {100 * perdida:.0f} % de los puntos seguidos (el máximo es "
            f"{100 * FRACCION_MAXIMA_PERDIDA:.0f} %)"
            + (f"; {detalle}" if detalle else "")
            + ": mejore la luz, fije la exposición y marque las zonas sobre superficies con textura",
            **medidas,
        )
    try:
        compensado = compensar(seguimiento)
    except ReferenciasInsuficientes as error:
        return _vacia(str(error), **medidas)
    observado = veredicto.observar(compensado, tiempos, banda)
    residuo = observado["residuo_px"]
    if residuo > config.RESIDUO_MAXIMO_PX:
        camara, motivo = veredicto.veredicto(observado)
        return _vacia(motivo, camara=camara, **medidas)

    crudo = np.array([np.asarray(z["desplazamiento_x_px"], float) for z in seguimiento["pisos"]])
    crudo = crudo - crudo[:, :1]
    # Cámara quieta: no se corrige nada. Restar un ajuste hecho sobre puro ruido solo le
    # sumaría ese ruido a los pisos.
    pisos_px = crudo if observado["quieta"] else compensado["pisos_px"]
    relativo = relativo_entre_pisos(pisos_px)
    cruda = crudo[-1]
    try:
        estimado = estimar_f0(relativo, tiempos, banda=banda, f_base_hz=f_base_hz)
    except ValueError as error:
        camara, _ = veredicto.veredicto(observado)
        return _vacia(str(error), camara=camara, **medidas)

    # ¿La cámara vibra con amplitud comparable justo donde está la torre? Se mira en el
    # último piso, el que más se mueve: lo que la cámara le metió contra lo que quedó.
    comparado = None
    if not observado["quieta"]:
        f_torre, ancho = veredicto.frecuencia_candidata(estimado)
        if f_torre is not None:
            comparado = veredicto.comparar(crudo[-1], compensado["pisos_px"][-1], tiempos, f_torre, ancho)
    camara, motivo_camara = veredicto.veredicto(observado, comparado)
    anulada = camara["decision"] == veredicto.ANULADA

    calidad = estimado["calidad"] * (1.0 - perdida) * (1.0 - 0.5 * min(1.0, residuo / RESIDUO_MAXIMO_PX))
    calidad = round(float(calidad), 3)
    motivo = None
    if anulada:
        motivo = motivo_camara
    elif not estimado["suficiente"]:
        motivo = estimado["motivo"]
    elif calidad < config.CALIDAD_MINIMA:
        fuera = (
            f"; el pico dominante cae fuera de lo esperado alrededor de {f_base_hz:g} Hz"
            if estimado["pico_fuera_de_rango"]
            else ""
        )
        motivo = (
            f"el pico de frecuencia no se distingue lo bastante del ruido (calidad {calidad:.2f}, "
            f"se pide {config.CALIDAD_MINIMA:g}){fuera}: dé golpecitos más firmes y deje oscilar la torre"
        )

    por_piso = []
    for i, serie in enumerate(relativo):
        try:
            f_piso = estimar_f0(serie[None, :], tiempos, banda=banda, f_base_hz=f_base_hz)["f0_hz"]
        except ValueError:
            f_piso = None
        if anulada:
            f_piso = None  # una medición anulada no entrega ninguna frecuencia
        amplitud = float(np.max(np.abs(serie - serie.mean()))) if np.isfinite(serie).all() else None
        por_piso.append({"piso": i + 1, "f_hz": _numero(f_piso, 3), "amplitud_px": _numero(amplitud, 3)})

    espectro = None
    f0_cruda = None
    if np.isfinite(cruda).all():
        f_c, p_c = espectro_potencia(cruda, tiempos, banda)
        f_r, p_r = espectro_potencia(relativo, tiempos, banda)
        frecuencias, (s_cruda, s_comp) = _reducir(f_c, p_c, p_r)
        espectro = {"frecuencias_hz": frecuencias, "cruda": s_cruda, "compensada": s_comp}
        f0_cruda = frecuencia_dominante(cruda, tiempos, banda)

    return {
        "f0_hz": None if anulada else _numero(estimado["f0_hz"], 3),
        "incertidumbre_hz": None if anulada else _numero(estimado["incertidumbre_hz"], 3),
        "calidad": 0.0 if anulada else calidad,
        "golpes_validos": int(estimado["golpes_validos"]),
        "aceptada": motivo is None,
        "motivo_rechazo": motivo,
        "f0_cruda_hz": _numero(f0_cruda, 3),
        "fps_real": medidas["fps_real"],
        "jitter_ms": medidas["jitter_ms"],
        "duracion_s": medidas["duracion_s"],
        "por_piso": por_piso,
        "espectro": espectro,
        "camara": camara,
    }
