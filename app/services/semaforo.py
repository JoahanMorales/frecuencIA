"""Semáforo determinista y orden de inspección (IDEA.md §5 paso 7).

Es tamizaje para priorizar inspecciones: ningún color certifica el estado de un
edificio. Solo usa tipos básicos de Python; no importa `app/schemas/`.
"""

import math

# Umbrales de demostración, sin calibrar. Este es el único lugar donde se definen.
UMBRAL_INCERTIDUMBRE_PCT = 5.0  # regla 3: u_pct mayor que esto no concluye
UMBRAL_ROJO_PCT = 15.0  # regla 4: caida_pct − u_pct mayor que esto
UMBRAL_AMARILLO_PCT = 5.0  # regla 5: caida_pct mayor o igual que esto
UMBRAL_SUBIDA_PCT = 5.0  # nota: la frecuencia subió más que esto

ORDEN_COLOR = ("rojo", "amarillo")
ORDEN_TIPO_USO = ("hospital", "escuela", "vivienda", "otro")

TEXTO_SIN_LINEA_BASE = "Sin línea base"
TEXTO_PENDIENTE = "Pendiente de medir tras el sismo"
TEXTO_NO_CONCLUYENTE = "Medición no concluyente"
TEXTO_ROJO = "Revisar primero"
TEXTO_AMARILLO = "Revisar pronto"
TEXTO_VERDE = "Sin cambio medible"
NOTA_FRECUENCIA_SUBIO = "la frecuencia subió; revisar la línea base"
NOTA_SIN_MEDICION = "no hay una medición aceptada que comparar con la línea base"
NOTA_SIN_INCERTIDUMBRE = "la incertidumbre no se midió"


def _numero(valor):
    """Devuelve `valor` como float finito, o None si no es un número utilizable."""
    if valor is None or isinstance(valor, bool):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return numero if math.isfinite(numero) else None


def _estado(color, texto, caida_pct=None, u_pct=None, nota=None):
    return {"color": color, "caida_pct": caida_pct, "u_pct": u_pct, "texto": texto, "nota": nota}


def clasificar(f_base_hz, inc_base_hz, f_actual_hz, inc_actual_hz, pendiente_tras_sismo=False):
    """Aplica las seis reglas de IDEA.md §5 paso 7, en ese orden.

    `f_actual_hz` es siempre la última medición aceptada; una rechazada no llega
    aquí. Devuelve un dict con `color`, `caida_pct`, `u_pct`, `texto` y `nota`.
    `caida_pct` y `u_pct` van con un decimal y las reglas se evalúan sobre esos
    valores redondeados, los mismos que se muestran en pantalla. Lo no medido es
    None, nunca 0.
    """
    f_base = _numero(f_base_hz)

    # Regla 1: sin línea base.
    if f_base is None or f_base <= 0:
        return _estado("gris", TEXTO_SIN_LINEA_BASE)

    # Regla 2: evento abierto y ninguna medición aceptada posterior a su inicio.
    if pendiente_tras_sismo:
        return _estado("gris", TEXTO_PENDIENTE)

    f_actual = _numero(f_actual_hz)
    if f_actual is None:
        return _estado("gris", TEXTO_NO_CONCLUYENTE, nota=NOTA_SIN_MEDICION)
    caida_pct = round(100.0 * (f_base - f_actual) / f_base, 1) + 0.0  # + 0.0 evita -0.0

    inc_base = _numero(inc_base_hz)
    inc_actual = _numero(inc_actual_hz)
    if inc_base is None or inc_actual is None:
        return _estado("gris", TEXTO_NO_CONCLUYENTE, caida_pct, None, NOTA_SIN_INCERTIDUMBRE)
    u_pct = round(100.0 * math.hypot(inc_base, inc_actual) / f_base, 1)

    # Regla 3: incertidumbre demasiado grande para concluir.
    if u_pct > UMBRAL_INCERTIDUMBRE_PCT:
        return _estado("gris", TEXTO_NO_CONCLUYENTE, caida_pct, u_pct)

    # Regla 4: caída clara aun descontando la incertidumbre.
    if round(caida_pct - u_pct, 1) > UMBRAL_ROJO_PCT:
        return _estado("rojo", TEXTO_ROJO, caida_pct, u_pct)

    # Regla 5: caída apreciable y mayor que la incertidumbre.
    if caida_pct >= UMBRAL_AMARILLO_PCT and caida_pct > u_pct:
        return _estado("amarillo", TEXTO_AMARILLO, caida_pct, u_pct)

    # Regla 6: en otro caso.
    nota = NOTA_FRECUENCIA_SUBIO if caida_pct < -UMBRAL_SUBIDA_PCT else None
    return _estado("verde", TEXTO_VERDE, caida_pct, u_pct, nota)


def ordenar(estados):
    """Devuelve la lista de inspección: rojo antes que amarillo, mayor caída
    primero y, en empate, hospital, escuela, vivienda, otro.

    Cada elemento es un dict con `color`, `caida_pct` y `tipo_uso` (más lo que
    quiera llevar quien llama, por ejemplo `edificio_id`). Gris y verde no entran.
    No modifica la entrada: devuelve copias con `prioridad` desde 1.
    """

    def clave(estado):
        caida = _numero(estado.get("caida_pct"))
        tipo_uso = estado.get("tipo_uso")
        if tipo_uso not in ORDEN_TIPO_USO:
            tipo_uso = "otro"
        return (
            ORDEN_COLOR.index(estado["color"]),
            -(caida if caida is not None else -math.inf),
            ORDEN_TIPO_USO.index(tipo_uso),
        )

    en_lista = [e for e in estados if e.get("color") in ORDEN_COLOR]
    return [dict(e, prioridad=i) for i, e in enumerate(sorted(en_lista, key=clave), start=1)]
