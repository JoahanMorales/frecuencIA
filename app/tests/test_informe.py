"""Informe para Protección Civil: cifras del cálculo, redacción con huecos (PU-016).

Ninguna prueba llama a la red: la redacción con Claude usa un cliente falso.
"""

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import obtener_config
from app.main import app
from app.schemas import AVISO_TAMIZAJE, Informe
from app.services import almacen, informe, redaccion

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
PALABRAS_PROHIBIDAS = re.compile(r"segur|habitable|colaps|derrumb|sin riesgo", re.IGNORECASE)


class ClienteFalso:
    """Doble del cliente de Anthropic: devuelve las frases que se le den y guarda cada pedido."""

    def __init__(self, frases=None, falla=None):
        self.frases = frases
        self.falla = falla
        self.pedidos = []
        self.messages = SimpleNamespace(create=self._crear)

    def _crear(self, **pedido):
        self.pedidos.append(pedido)
        if self.falla is not None:
            raise self.falla
        bloque = SimpleNamespace(type="tool_use", name=redaccion.HERRAMIENTA, input=self.frases)
        return SimpleNamespace(content=[bloque], stop_reason="tool_use")


FRASES_BUENAS = {
    "resumen": "Tras «{{evento}}» conviene revisar primero {{n_rojos}} y pronto {{n_amarillos}}.",
    "porque_rojo": "Bajó {{caida_pct}} % (de {{f_base_hz}} Hz a {{f_actual_hz}} Hz), más que su margen de {{u_pct}} %.",
    "porque_amarillo": "Bajó {{caida_pct}} %, por encima de su margen de {{u_pct}} %.",
}


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pulso.sqlite3"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("DEMO_MODE", raising=False)
    # Ningún .env de la máquina se lee en las pruebas.
    monkeypatch.setattr(redaccion, "ARCHIVO_ENV", tmp_path / "no-existe.env")
    obtener_config.cache_clear()
    yield TestClient(app)
    obtener_config.cache_clear()


def _medicion(cliente, edificio_id: str, f0_hz: float, incertidumbre_hz: float = 0.05) -> dict:
    datos = json.loads((FIXTURES / "medicion_sana.json").read_text(encoding="utf-8"))
    datos.pop("id", None)
    datos.pop("evento_id", None)
    datos.update(edificio_id=edificio_id, f0_hz=f0_hz, incertidumbre_hz=incertidumbre_hz)
    respuesta = cliente.post("/api/mediciones", json=datos)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


@pytest.fixture
def sismo_con_rojo_y_amarillo(cliente):
    """Torre A cae 4.2 → 3.4 Hz (rojo), Torre B cae 4.2 → 3.9 Hz (amarillo), Torre C queda sin medir."""
    torre_a, torre_b = (e["id"] for e in cliente.get("/api/edificios").json())
    nueva = {"nombre": "Torre C · maqueta", "tipo_uso": "otro", "pisos": 3, "lat": 19.4327, "lon": -99.1331}
    torre_c = cliente.post("/api/edificios", json=nueva).json()["id"]
    for torre in (torre_a, torre_b, torre_c):
        base = _medicion(cliente, torre, 4.2)
        cliente.post(f"/api/edificios/{torre}/linea-base", json={"medicion_id": base["id"]})
    evento = almacen.crear_evento("Sismo de prueba")
    _medicion(cliente, torre_b, 3.9)
    _medicion(cliente, torre_a, 3.4)
    return {"evento": evento, "rojo": torre_a, "amarillo": torre_b, "sin_medir": torre_c}


def test_el_orden_del_informe_sale_del_calculo(cliente, sismo_con_rojo_y_amarillo):
    evento = sismo_con_rojo_y_amarillo["evento"]
    respuesta = cliente.post(f"/api/eventos/{evento['id']}/informe")
    assert respuesta.status_code == 201, respuesta.text
    cuerpo = Informe.model_validate(respuesta.json())

    assert [r.edificio_id for r in cuerpo.orden] == [
        sismo_con_rojo_y_amarillo["rojo"],
        sismo_con_rojo_y_amarillo["amarillo"],
    ]
    rojo, amarillo = cuerpo.orden
    assert (rojo.prioridad, rojo.color, rojo.texto) == (1, "rojo", "Revisar primero")
    assert (rojo.f_base_hz, rojo.f_actual_hz) == (4.2, 3.4)
    assert rojo.caida_pct == 19.0 and rojo.u_pct == 1.7
    assert (amarillo.prioridad, amarillo.color, amarillo.caida_pct) == (2, "amarillo", 7.1)
    # El porqué lleva las cifras del cálculo, no otras.
    assert "19.0 %" in rojo.porque and "4.2 Hz" in rojo.porque and "3.4 Hz" in rojo.porque
    assert "7.1 %" in amarillo.porque
    assert cuerpo.evento_id == evento["id"]

    # GET devuelve el último informe generado; 404 si el evento no existe.
    assert cliente.get(f"/api/eventos/{evento['id']}/informe").json() == respuesta.json()
    assert cliente.post("/api/eventos/evt-nada/informe").status_code == 404
    assert cliente.get("/api/eventos/evt-nada/informe").status_code == 404


def test_una_frase_del_modelo_con_cifras_propias_se_descarta(cliente, sismo_con_rojo_y_amarillo):
    evento_id = sismo_con_rojo_y_amarillo["evento"]["id"]

    # Frases válidas: se usan y el informe dice que las redactó Claude, con las cifras del cálculo.
    falso = ClienteFalso(FRASES_BUENAS)
    bueno = informe.generar(evento_id, redaccion.RedaccionClaude(cliente=falso, modelo="modelo-de-prueba"))
    assert bueno["redaccion"] == "claude"
    assert len(falso.pedidos) == 1 and falso.pedidos[0]["model"] == "modelo-de-prueba"
    assert bueno["orden"][0]["porque"] == "Bajó 19.0 % (de 4.2 Hz a 3.4 Hz), más que su margen de 1.7 %."
    assert "{{" not in bueno["texto"]

    # Una cifra escrita por el modelo, un hueco desconocido o una salida fuera del esquema → plantilla.
    malas = [
        {**FRASES_BUENAS, "porque_rojo": "Bajó 25 % y hay que revisarlo ya."},
        {**FRASES_BUENAS, "resumen": "Revisar {{n_rojos}} edificios en {{horas}}."},
        {"resumen": "Solo un resumen, sin lo demás."},
    ]
    for frases in malas:
        resultado = informe.generar(evento_id, redaccion.RedaccionClaude(cliente=ClienteFalso(frases), modelo="m"))
        assert resultado["redaccion"] == "plantilla", frases
        assert "25" not in resultado["orden"][0]["porque"]
        assert resultado["orden"][0]["porque"] == informe.generar(evento_id, redaccion.RedaccionPlantilla())[
            "orden"
        ][0]["porque"]

    # Sin red: la llamada falla y el informe sale de la plantilla.
    sin_red = redaccion.RedaccionClaude(cliente=ClienteFalso(falla=ConnectionError("sin red")), modelo="m")
    assert informe.generar(evento_id, sin_red)["redaccion"] == "plantilla"


def test_sin_llave_usa_plantilla_y_lo_declara(cliente, sismo_con_rojo_y_amarillo, monkeypatch):
    evento_id = sismo_con_rojo_y_amarillo["evento"]["id"]
    assert isinstance(redaccion.redactor_por_defecto(), redaccion.RedaccionPlantilla)
    respuesta = cliente.post(f"/api/eventos/{evento_id}/informe")
    assert respuesta.status_code == 201
    assert respuesta.json()["redaccion"] == "plantilla"

    # Con DEMO_MODE también es plantilla, aunque hubiera llave (falsa: nunca se usa).
    monkeypatch.setenv("ANTHROPIC_API_KEY", "llave-falsa-de-prueba")
    monkeypatch.setenv("DEMO_MODE", "true")
    obtener_config.cache_clear()
    assert isinstance(redaccion.redactor_por_defecto(), redaccion.RedaccionPlantilla)
    assert cliente.post(f"/api/eventos/{evento_id}/informe").json()["redaccion"] == "plantilla"

    # Con llave y sin DEMO_MODE se elige Claude (no se llama: solo se construye).
    monkeypatch.setenv("DEMO_MODE", "false")
    obtener_config.cache_clear()
    assert isinstance(redaccion.redactor_por_defecto(), redaccion.RedaccionClaude)


def test_el_informe_siempre_trae_el_aviso_de_tamizaje(cliente, sismo_con_rojo_y_amarillo):
    evento_id = sismo_con_rojo_y_amarillo["evento"]["id"]
    vacio = almacen.cerrar_evento(evento_id) and almacen.crear_evento("Réplica sin medir")
    redactores = [
        redaccion.RedaccionPlantilla(),
        redaccion.RedaccionClaude(cliente=ClienteFalso(FRASES_BUENAS), modelo="m"),
    ]
    for evento in (evento_id, vacio["id"]):
        for redactor in redactores:
            assert informe.generar(evento, redactor)["aviso_tamizaje"] == AVISO_TAMIZAJE
        respuesta = cliente.post(f"/api/eventos/{evento}/informe").json()
        assert respuesta["aviso_tamizaje"] == AVISO_TAMIZAJE


def test_el_texto_no_afirma_que_un_edificio_es_seguro(cliente, sismo_con_rojo_y_amarillo):
    evento_id = sismo_con_rojo_y_amarillo["evento"]["id"]
    resultado = informe.generar(evento_id, redaccion.RedaccionPlantilla())
    textos = [resultado["texto"], *(r["porque"] for r in resultado["orden"])]
    for texto in textos:
        assert not PALABRAS_PROHIBIDAS.search(texto), texto

    # Si el modelo lo afirma, su redacción se descarta.
    afirma = {**FRASES_BUENAS, "resumen": "Los demás edificios son seguros y habitables tras «{{evento}}»."}
    descartado = informe.generar(evento_id, redaccion.RedaccionClaude(cliente=ClienteFalso(afirma), modelo="m"))
    assert descartado["redaccion"] == "plantilla"
    assert not PALABRAS_PROHIBIDAS.search(descartado["texto"])


def test_evento_sin_mediciones_lo_dice(cliente):
    evento = almacen.crear_evento("Sismo sin medir")
    respuesta = cliente.post(f"/api/eventos/{evento['id']}/informe")
    assert respuesta.status_code == 201
    cuerpo = Informe.model_validate(respuesta.json())
    assert cuerpo.orden == []
    assert "Todavía no hay mediciones aceptadas" in cuerpo.texto
    assert "«Sismo sin medir»" in cuerpo.texto
    # No es un informe con ceros: no dice «0 edificios» ni lista conteos vacíos.
    assert not re.search(r"\b0\b", cuerpo.texto)
    assert cuerpo.aviso_tamizaje == AVISO_TAMIZAJE
