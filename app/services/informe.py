"""Informe para Protección Civil (IDEA.md §4 paso 4, §5 «Claude no produce cifras»).

El orden de inspección y todas las cifras salen del cálculo: la línea base de cada edificio
contra su última medición aceptada dentro del evento, clasificadas con `semaforo.clasificar` y
ordenadas con `semaforo.ordenar`. La redacción (plantilla o Claude) solo aporta frases con
huecos que este módulo llena. Es tamizaje: nunca certifica el estado de un edificio.
"""

from app.schemas import AVISO_TAMIZAJE, Informe
from app.services import almacen, redaccion, semaforo

TEXTO_SIN_MEDICIONES = (
    "Todavía no hay mediciones aceptadas posteriores a «{evento}». "
    "No hay orden de inspección que proponer: falta tomar el pulso de los edificios."
)
NOTA_DEMO = "Incluye datos sintéticos o de demostración."


def _pct(valor: float) -> str:
    return f"{valor:.1f}"


def _hz(valor: float) -> str:
    return f"{round(valor, 2):g}"


def _umbral(valor: float) -> str:
    return f"{valor:g}"


def _renglones(evento_id: str) -> tuple[list[dict], int, int]:
    """Renglones rojo/amarillo ordenados, cuántos edificios quedan sin medir y cuántos se midieron."""
    candidatos, sin_medir, medidos = [], 0, 0
    for edificio in almacen.listar_edificios():
        if not edificio["linea_base_id"]:
            continue
        base = almacen.obtener_medicion(edificio["linea_base_id"])
        if base is None:
            continue
        actual = almacen.ultima_aceptada(edificio["id"], evento_id=evento_id)
        if actual is None:
            sin_medir += 1
            continue
        medidos += 1
        estado = semaforo.clasificar(
            base["f0_hz"], base["incertidumbre_hz"], actual["f0_hz"], actual["incertidumbre_hz"]
        )
        if estado["color"] not in semaforo.ORDEN_COLOR:
            continue
        candidatos.append(
            {
                "edificio_id": edificio["id"],
                "nombre": edificio["nombre"],
                "tipo_uso": edificio["tipo_uso"],
                "demo_data": bool(edificio["demo_data"] or base.get("demo_data") or actual.get("demo_data")),
                "color": estado["color"],
                "texto": estado["texto"],
                "caida_pct": estado["caida_pct"],
                "u_pct": estado["u_pct"],
                "f_base_hz": base["f0_hz"],
                "incertidumbre_base_hz": base["incertidumbre_hz"],
                "f_actual_hz": actual["f0_hz"],
                "incertidumbre_actual_hz": actual["incertidumbre_hz"],
            }
        )
    return semaforo.ordenar(candidatos), sin_medir, medidos


def generar(evento_id: str, redactor=None) -> dict:
    """Arma el Informe del evento (sin guardarlo). `KeyError` si el evento no existe."""
    evento = almacen.obtener_evento(evento_id)
    if evento is None:
        raise KeyError(evento_id)
    orden, sin_medir, medidos = _renglones(evento_id)
    quien, frases = redaccion.redactar(redactor or redaccion.redactor_por_defecto())

    for renglon in orden:
        frase = frases.porque_rojo if renglon["color"] == "rojo" else frases.porque_amarillo
        renglon["porque"] = redaccion.llenar(
            frase,
            {
                "nombre": renglon["nombre"],
                "caida_pct": _pct(renglon["caida_pct"]),
                "u_pct": _pct(renglon["u_pct"]),
                "f_base_hz": _hz(renglon["f_base_hz"]),
                "f_actual_hz": _hz(renglon["f_actual_hz"]),
            },
        )

    if medidos == 0:
        texto = TEXTO_SIN_MEDICIONES.format(evento=evento["nombre"])
    else:
        texto = redaccion.llenar(
            frases.resumen,
            {
                "evento": evento["nombre"],
                "n_rojos": str(sum(r["color"] == "rojo" for r in orden)),
                "n_amarillos": str(sum(r["color"] == "amarillo" for r in orden)),
                "n_sin_medir": str(sin_medir),
                "umbral_amarillo": _umbral(semaforo.UMBRAL_AMARILLO_PCT),
                "umbral_rojo": _umbral(semaforo.UMBRAL_ROJO_PCT),
            },
        )
    demo_data = any(r["demo_data"] for r in orden)
    if demo_data:
        texto = f"{texto} {NOTA_DEMO}"

    informe = Informe.model_validate(
        {
            "evento_id": evento_id,
            "generado_en": almacen.ahora(),
            "redaccion": quien,
            "demo_data": demo_data,
            "orden": orden,
            "texto": texto,
            "aviso_tamizaje": AVISO_TAMIZAJE,
        }
    )
    return informe.model_dump(mode="json")
