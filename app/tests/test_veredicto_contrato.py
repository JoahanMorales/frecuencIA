"""El contrato gana el bloque `camara` sin romper las mediciones que ya existen (PU-035)."""

import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas import Medicion, MedicionEntrada

RAIZ = Path(__file__).resolve().parents[2]
FIXTURES = RAIZ / "app" / "fixtures"
CONTRATO = RAIZ / "docs" / "CONTRATO.md"
CAMPOS_CAMARA = {"movimiento_px", "rotacion_grados", "residuo_px", "f_camara_hz", "decision", "explicacion"}


def _leer(nombre: str) -> dict:
    return json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))


def _camara(**cambios) -> dict:
    bloque = {
        "movimiento_px": 2.7488,
        "rotacion_grados": 0.4184,
        "residuo_px": 0.0314,
        "f_camara_hz": 1.3,
        "decision": "compensada",
        "explicacion": "La cámara se movió 2.75 px a 1.3 Hz y se corrigió.",
    }
    bloque.update(cambios)
    return bloque


def test_medicion_antigua_sin_bloque_camara_sigue_valida():
    # Una medición guardada antes de PU-035 no trae `camara`.
    for nombre in ("medicion_sana.json", "medicion_danada.json", "medicion_rechazada.json"):
        antigua = _leer(nombre)
        antigua.pop("camara", None)
        medicion = Medicion.model_validate(antigua)
        salida = medicion.model_dump(mode="json")
        assert "camara" in salida and salida["camara"] is None, "lo no medido es null"
        assert {k: v for k, v in salida.items() if k != "camara"} == antigua, nombre
    # Con el bloque, ida y vuelta sin pérdida, también en lo que envía un nodo.
    nueva = {**_leer("medicion_sana.json"), "camara": _camara()}
    assert Medicion.model_validate(nueva).model_dump(mode="json")["camara"] == _camara()
    entrada = {k: v for k, v in nueva.items() if k not in ("id", "evento_id")}
    assert MedicionEntrada.model_validate(entrada).model_dump(mode="json")["camara"] == _camara()
    quieta = _camara(decision="quieta", f_camara_hz=None, movimiento_px=0.0013, rotacion_grados=0.0026)
    assert Medicion.model_validate({**nueva, "camara": quieta}).camara.f_camara_hz is None
    # El bloque se valida: tres decisiones, explicación obligatoria, nada negativo.
    for malo in (
        _camara(decision="movida"),
        _camara(explicacion=""),
        _camara(movimiento_px=-0.1),
        _camara(f_camara_hz=0),
    ):
        with pytest.raises(ValidationError):
            Medicion.model_validate({**nueva, "camara": malo})
    # Una medición anulada por la cámara nunca entrega frecuencia ni queda aceptada.
    with pytest.raises(ValidationError):
        Medicion.model_validate({**nueva, "camara": _camara(decision="anulada")})
    rechazada = {**_leer("medicion_rechazada.json"), "camara": _camara(decision="anulada", f_camara_hz=4.0)}
    assert Medicion.model_validate(rechazada).camara.decision == "anulada"
    with pytest.raises(ValidationError):
        Medicion.model_validate({**rechazada, "f0_hz": 4.2, "incertidumbre_hz": 0.05})


def test_el_contrato_documenta_el_bloque_camara_con_un_ejemplo_de_cada_decision():
    texto = CONTRATO.read_text(encoding="utf-8")
    assert "### Camara" in texto
    for campo in CAMPOS_CAMARA:
        assert f"`{campo}`" in texto, campo
    ejemplos = re.findall(r"<!-- esquema: (?:Medicion|MedicionEntrada) -->\s*```json\n(.*?)\n```", texto, re.DOTALL)
    decisiones = set()
    for cuerpo in ejemplos:
        camara = json.loads(cuerpo).get("camara")
        if camara:
            assert set(camara) == CAMPOS_CAMARA
            decisiones.add(camara["decision"])
    assert decisiones == {"quieta", "compensada", "anulada"}
    # Los fixtures de medición traen su bloque.
    for nombre in ("medicion_sana.json", "medicion_danada.json"):
        assert set(_leer(nombre)["camara"]) == CAMPOS_CAMARA, nombre
