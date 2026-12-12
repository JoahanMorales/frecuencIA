"""Pruebas del contrato de datos (PU-002, IDEA.md §6)."""

import json
import re
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

import app.schemas as esquemas
from app.schemas import Estado, Medicion

RAIZ = Path(__file__).resolve().parents[2]
FIXTURES = RAIZ / "app" / "fixtures"
CONTRATO = RAIZ / "docs" / "CONTRATO.md"

# Un ejemplo válido por entidad: archivo -> esquema.
FIXTURE_ESQUEMA = {
    "edificio.json": "Edificio",
    "medicion_sana.json": "Medicion",
    "medicion_danada.json": "Medicion",
    "medicion_rechazada.json": "Medicion",
    "zonas.json": "Zonas",
    "evento_sismico.json": "EventoSismico",
    "estado_sin_linea_base.json": "Estado",
    "estado_rojo.json": "Estado",
    "referencia.json": "Referencia",
    "informe.json": "Informe",
}


def _leer(nombre: str) -> dict:
    return json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))


def _medicion(**cambios) -> dict:
    datos = _leer("medicion_sana.json")
    datos.update(cambios)
    return datos


def test_cada_fixture_valida_contra_su_esquema():
    presentes = {p.name for p in FIXTURES.glob("*.json")}
    assert presentes == set(FIXTURE_ESQUEMA), (
        "cada fixture declara su esquema y no falta ninguno"
    )
    for nombre, esquema in FIXTURE_ESQUEMA.items():
        crudo = _leer(nombre)
        modelo = getattr(esquemas, esquema).model_validate(crudo)
        # Ida y vuelta sin pérdida: el fixture ya está en la forma que sirve la API.
        assert modelo.model_dump(mode="json") == crudo, nombre
    for nombre in (
        "medicion_sana.json",
        "medicion_danada.json",
        "medicion_rechazada.json",
    ):
        crudo = _leer(nombre)
        assert crudo["origen"] == "sintetico" and crudo["demo_data"] is True, nombre
    assert _leer("medicion_sana.json")["f0_hz"] == 4.2
    assert _leer("medicion_danada.json")["f0_hz"] == 3.4
    assert _leer("medicion_rechazada.json")["aceptada"] is False


def test_medicion_rechaza_frecuencia_negativa():
    for campo in ("f0_hz", "f0_cruda_hz", "incertidumbre_hz"):
        with pytest.raises(ValidationError):
            Medicion.model_validate(_medicion(**{campo: -4.2}))
    with pytest.raises(ValidationError):
        Medicion.model_validate(_medicion(f0_hz=0))
    with pytest.raises(ValidationError):
        Medicion.model_validate(_medicion(calidad=1.2))


def test_estado_sin_linea_base_tiene_caida_nula():
    crudo = _leer("estado_sin_linea_base.json")
    estado = Estado.model_validate(crudo)
    assert estado.color == "gris"
    assert estado.texto == "Sin línea base"
    assert estado.caida_pct is None and estado.u_pct is None
    assert estado.prioridad is None
    # Lo no medido es null, nunca 0.
    with pytest.raises(ValidationError):
        Estado.model_validate({**crudo, "caida_pct": 0})
    with pytest.raises(ValidationError):
        Estado.model_validate(
            {**crudo, "color": "verde", "texto": "Sin cambio medible"}
        )
    with pytest.raises(ValidationError):
        Estado.model_validate({**crudo, "color": "azul"})


def test_medicion_exige_motivo_si_no_es_aceptada():
    rechazada = _leer("medicion_rechazada.json")
    assert Medicion.model_validate(rechazada).motivo_rechazo
    for motivo in (None, "", "   "):
        with pytest.raises(ValidationError):
            Medicion.model_validate({**rechazada, "motivo_rechazo": motivo})
    # Una aceptada no lleva motivo de rechazo y sí lleva su frecuencia.
    with pytest.raises(ValidationError):
        Medicion.model_validate(_medicion(motivo_rechazo="pico poco prominente"))
    with pytest.raises(ValidationError):
        Medicion.model_validate(_medicion(f0_hz=None))


def test_medicion_sintetica_exige_demo_data():
    with pytest.raises(ValidationError):
        Medicion.model_validate(_medicion(origen="sintetico", demo_data=False))
    assert (
        Medicion.model_validate(_medicion(origen="camara", demo_data=False)).demo_data
        is False
    )
    with pytest.raises(ValidationError):
        Medicion.model_validate(_medicion(origen="video"))


def test_los_tiempos_son_utc_y_los_pct_llevan_un_decimal():
    medicion = Medicion.model_validate(_medicion(tomada_en="2026-12-11T20:00:00-06:00"))
    assert medicion.model_dump(mode="json")["tomada_en"] == "2026-12-12T02:00:00Z"
    with pytest.raises(ValidationError):
        Medicion.model_validate(_medicion(tomada_en="2026-12-12T02:00:00"))
    rojo = _leer("estado_rojo.json")
    assert Estado.model_validate({**rojo, "caida_pct": 19.04761}).caida_pct == 19.0
    with pytest.raises(ValidationError):
        Estado.model_validate({**rojo, "caida_pct": 120})


def _ejemplos_del_contrato() -> list[tuple[str, str]]:
    texto = CONTRATO.read_text(encoding="utf-8")
    patron = re.compile(r"<!-- esquema: ([^>]+?) -->\s*```json\n(.*?)\n```", re.DOTALL)
    return patron.findall(texto)


def test_los_ejemplos_del_contrato_validan_contra_los_esquemas():
    ejemplos = _ejemplos_del_contrato()
    assert len(ejemplos) >= 25, "un ejemplo JSON por ruta y por evento SSE"
    for esquema, cuerpo in ejemplos:
        crudo = json.loads(cuerpo)
        if esquema.startswith("lista de "):
            tipo = list[getattr(esquemas, esquema.removeprefix("lista de "))]
        elif esquema.endswith(" o null"):
            tipo = getattr(esquemas, esquema.removesuffix(" o null")) | None
        else:
            tipo = getattr(esquemas, esquema)
        adaptador = TypeAdapter(tipo)
        valor = adaptador.validate_python(crudo)
        assert adaptador.dump_python(valor, mode="json") == crudo, esquema


RUTAS = [
    "GET /api/edificios",
    "POST /api/edificios",
    "GET /api/edificios/{id}",
    "POST /api/edificios/{id}/linea-base",
    "POST /api/mediciones",
    "GET /api/eventos",
    "POST /api/eventos",
    "GET /api/eventos/abierto",
    "POST /api/eventos/{id}/cerrar",
    "GET /api/eventos/{id}/prioridad",
    "GET /api/eventos/{id}/informe",
    "POST /api/eventos/{id}/informe",
    "GET /api/edificios/{id}/referencias",
    "POST /api/edificios/{id}/referencias",
    "GET /api/nodo/estado",
    "GET /api/nodo/cuadro.jpg",
    "PUT /api/nodo/zonas",
    "POST /api/nodo/medir",
    "GET /api/stream",
]


def test_el_contrato_lista_cada_ruta_y_cada_evento_sse():
    texto = CONTRATO.read_text(encoding="utf-8")
    for ruta in RUTAS:
        assert f"### `{ruta}`" in texto, ruta
    for evento in ("medicion", "estado", "evento", "nodo_progreso"):
        assert f"### Evento `{evento}`" in texto, evento
