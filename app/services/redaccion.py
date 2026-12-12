"""Redacción del informe con huecos (IDEA.md §5 «Claude no produce cifras», §7).

El modelo solo escribe frases con huecos `{{nombre}}`; el programa los llena con las cifras
del cálculo. Dos implementaciones con la misma interfaz (`nombre` y `frases()`):

- `RedaccionPlantilla`: texto fijo, sin servicios externos.
- `RedaccionClaude`: pide las frases al modelo de `MODELO_CLAUDE` con salida estructurada
  (una herramienta con esquema) y la valida.

Una frase del modelo se descarta, y con ella toda su redacción, si trae un dígito fuera de un
hueco, un hueco desconocido, llaves sueltas, una afirmación de seguridad o si no valida contra
el esquema. Sin llave, con `DEMO_MODE` o si la llamada falla, se usa la plantilla.
"""

import logging
import re
from pathlib import Path

import anthropic
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.config import obtener_config

registro = logging.getLogger(__name__)

HERRAMIENTA = "redactar_informe"
ARCHIVO_ENV = Path(__file__).resolve().parent.parent.parent / ".env"
LARGO_MAXIMO = 400

# Huecos que cada frase puede usar. El programa los llena; el modelo nunca escribe cifras.
HUECOS = {
    "resumen": {"evento", "n_rojos", "n_amarillos", "n_sin_medir", "umbral_amarillo", "umbral_rojo"},
    "porque_rojo": {"nombre", "caida_pct", "u_pct", "f_base_hz", "f_actual_hz"},
    "porque_amarillo": {"nombre", "caida_pct", "u_pct", "f_base_hz", "f_actual_hz"},
}

_HUECO = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")
# Tamizaje, no certificación (IDEA.md §1): ninguna frase dice que un edificio es seguro,
# habitable o que va a colapsar.
_AFIRMACIONES = re.compile(r"segur|habitable|colaps|derrumb|sin riesgo|se va a caer", re.IGNORECASE)


class Frases(BaseModel):
    """Salida estructurada de la redacción: frases con huecos, sin cifras."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    resumen: str = Field(min_length=1, max_length=LARGO_MAXIMO)
    porque_rojo: str = Field(min_length=1, max_length=LARGO_MAXIMO)
    porque_amarillo: str = Field(min_length=1, max_length=LARGO_MAXIMO)


class FraseInvalida(ValueError):
    """Una frase no cumple las reglas de los huecos."""


def validar_frase(campo: str, frase: str) -> None:
    """Lanza `FraseInvalida` si la frase trae cifras propias, huecos ajenos o afirmaciones prohibidas."""
    desconocidos = set(_HUECO.findall(frase)) - HUECOS[campo]
    if desconocidos:
        raise FraseInvalida(f"{campo}: huecos desconocidos {sorted(desconocidos)}")
    sin_huecos = _HUECO.sub("", frase)
    if "{" in sin_huecos or "}" in sin_huecos:
        raise FraseInvalida(f"{campo}: llaves fuera de un hueco")
    if re.search(r"\d", sin_huecos):
        raise FraseInvalida(f"{campo}: una cifra fuera de un hueco")
    if _AFIRMACIONES.search(sin_huecos):
        raise FraseInvalida(f"{campo}: afirma algo que el tamizaje no puede afirmar")


def validar_frases(frases: Frases) -> Frases:
    for campo in HUECOS:
        validar_frase(campo, getattr(frases, campo))
    return frases


def llenar(frase: str, valores: dict[str, str]) -> str:
    """Pone en cada hueco su valor calculado."""
    return _HUECO.sub(lambda m: valores[m.group(1)], frase)


PLANTILLA = Frases(
    resumen=(
        "Orden de inspección sugerido tras «{{evento}}». Por revisar primero: {{n_rojos}}. "
        "Por revisar pronto: {{n_amarillos}}. Sin medir después del sismo: {{n_sin_medir}}. "
        "Los umbrales de {{umbral_amarillo}} % y {{umbral_rojo}} % son umbrales de demostración, sin calibrar."
    ),
    porque_rojo=(
        "Su frecuencia natural bajó {{caida_pct}} % respecto a su línea base "
        "(de {{f_base_hz}} Hz a {{f_actual_hz}} Hz), más que la incertidumbre de la medición ({{u_pct}} %)."
    ),
    porque_amarillo=(
        "Su frecuencia natural bajó {{caida_pct}} % respecto a su línea base "
        "(de {{f_base_hz}} Hz a {{f_actual_hz}} Hz); la caída supera la incertidumbre de la medición "
        "({{u_pct}} %), pero no tanto como para revisarlo primero."
    ),
)


class RedaccionPlantilla:
    """Texto fijo con huecos: funciona sin llave y sin red."""

    nombre = "plantilla"

    def frases(self) -> Frases:
        return PLANTILLA


_INSTRUCCIONES = f"""Redactas, en español llano y sin tecnicismos, frases para el informe que recibe \
Protección Civil de la Ciudad de México después de un sismo. Pulso Urbano es tamizaje para priorizar \
inspecciones: no certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.

Reglas obligatorias:
- No escribas ningún número ni dígito. Cada cifra va en un hueco con la forma {{{{nombre}}}}; el programa lo llena.
- Usa solo los huecos permitidos de cada frase.
- Nunca digas que un edificio es seguro, habitable o que va a colapsar o derrumbarse.
- Una o dos oraciones por frase, sin emojis.

Huecos permitidos:
- resumen: {{{{evento}}}} (nombre del sismo), {{{{n_rojos}}}} y {{{{n_amarillos}}}} (cuántos edificios revisar \
primero y pronto), {{{{n_sin_medir}}}} (cuántos faltan de medir), {{{{umbral_amarillo}}}} y {{{{umbral_rojo}}}} \
(umbrales en %, de demostración y sin calibrar: dilo).
- porque_rojo y porque_amarillo (por qué un edificio va en la lista): {{{{nombre}}}}, {{{{caida_pct}}}} (caída de \
su frecuencia natural en %), {{{{u_pct}}}} (incertidumbre en %), {{{{f_base_hz}}}} y {{{{f_actual_hz}}}} (frecuencia \
antes y después, en Hz).

Responde solo con la herramienta {HERRAMIENTA}."""


class RedaccionClaude:
    """Pide las frases al modelo y las valida. Cualquier falla lanza una excepción: quien llama usa la plantilla."""

    nombre = "claude"

    def __init__(self, cliente, modelo: str):
        self.cliente = cliente
        self.modelo = modelo

    def frases(self) -> Frases:
        respuesta = self.cliente.messages.create(
            model=self.modelo,
            max_tokens=1024,
            system=_INSTRUCCIONES,
            messages=[{"role": "user", "content": "Redacta las tres frases del informe."}],
            tools=[
                {
                    "name": HERRAMIENTA,
                    "description": "Entrega las frases del informe con huecos y sin cifras.",
                    "input_schema": Frases.model_json_schema(),
                }
            ],
            tool_choice={"type": "tool", "name": HERRAMIENTA},
        )
        bloque = next(
            (b for b in respuesta.content if getattr(b, "type", None) == "tool_use" and b.name == HERRAMIENTA),
            None,
        )
        if bloque is None:
            raise FraseInvalida("el modelo no usó la herramienta")
        return validar_frases(Frases.model_validate(bloque.input))


def redactar(redactor) -> tuple[str, Frases]:
    """Las frases del redactor y quién las escribió; con cualquier falla, las de la plantilla."""
    try:
        return redactor.nombre, redactor.frases()
    except (FraseInvalida, ValidationError) as error:
        registro.warning("Redacción del modelo descartada: %s", error)
    # Sin red, sin cuota, error del servicio o una respuesta con otra forma: la demo sigue.
    except (anthropic.APIError, OSError, AttributeError, TypeError, KeyError) as error:
        registro.warning("Redacción del modelo no disponible (%s); se usa la plantilla", type(error).__name__)
    return RedaccionPlantilla.nombre, PLANTILLA


class _Llave(BaseSettings):
    """Solo se consulta si la llave existe; su valor nunca se imprime ni se registra."""

    model_config = SettingsConfigDict(env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True)

    anthropic_api_key: SecretStr | None = None


def redactor_por_defecto():
    """Plantilla con `DEMO_MODE` o sin `ANTHROPIC_API_KEY`; si no, Claude con el modelo de `MODELO_CLAUDE`."""
    config = obtener_config()
    if config.demo_mode:
        return RedaccionPlantilla()
    llave = _Llave(_env_file=ARCHIVO_ENV).anthropic_api_key
    if llave is None or not llave.get_secret_value():
        return RedaccionPlantilla()
    cliente = anthropic.Anthropic(api_key=llave.get_secret_value(), timeout=20.0, max_retries=1)
    return RedaccionClaude(cliente=cliente, modelo=config.modelo_claude)
