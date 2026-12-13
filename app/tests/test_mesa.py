"""Mesa sísmica: el servidor reenvía las órdenes a la mesa (docs/mesa.md). La clave nunca sale."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import mesa

CLAVE = "clave-de-prueba-123"
ESTADO_MESA = {
    "conectado": True, "puerto": "/dev/ttyACM0", "moviendo": True, "intensidad": 5, "segundos": 20,
    "ms": 1500, "fuerza": 80, "motor": 70, "ultimo_mensaje": "D,1500,80,70", "historial": [],
    "escenario": "replicas", "fase": 1, "fases": 4,
}


class MesaFalsa:
    """Hace de servidor de la mesa: anota lo que recibe y exige la clave en las órdenes."""

    def __init__(self):
        self.pedidos = []

    def __call__(self, pedido: httpx.Request) -> httpx.Response:
        cuerpo = json.loads(pedido.content) if pedido.content else None
        self.pedidos.append((pedido.method, pedido.url.path, cuerpo, pedido.headers.get("X-Token"), str(pedido.url)))
        if pedido.url.path == "/api/estado":
            return httpx.Response(200, json=ESTADO_MESA)
        if pedido.headers.get("X-Token") != CLAVE:
            return httpx.Response(401, json={"ok": False, "error": "clave incorrecta"})
        return httpx.Response(200, json={"ok": True, "token": CLAVE})


@pytest.fixture
def cliente():
    yield TestClient(app)
    mesa.transporte = None


@pytest.fixture
def con_mesa(monkeypatch):
    monkeypatch.setenv("MESA_URL", "http://mesa.prueba:5000")
    monkeypatch.setenv("MESA_TOKEN", CLAVE)
    falsa = MesaFalsa()
    mesa.transporte = httpx.MockTransport(falsa)
    return falsa


@pytest.fixture
def sin_mesa(monkeypatch):
    monkeypatch.setenv("MESA_URL", "")
    monkeypatch.setenv("MESA_TOKEN", "")
    monkeypatch.setattr(mesa, "ARCHIVO_ENV", None)


def test_sin_mesa_configurada_dice_no_disponible(cliente, sin_mesa):
    estado = cliente.get("/api/mesa/estado")
    assert estado.status_code == 200
    assert estado.json()["disponible"] is False
    assert "MESA_URL" in estado.json()["motivo"]
    assert estado.json()["temblando"] is False
    orden = cliente.post("/api/mesa/sismo", json={"intensidad": 3, "segundos": 5})
    assert orden.status_code == 503
    assert "MESA_URL" in orden.json()["detail"]


def test_la_clave_no_sale_en_ninguna_respuesta(cliente, con_mesa):
    respuestas = [
        cliente.get("/api/mesa/estado"),
        cliente.post("/api/mesa/sismo", json={"intensidad": 3, "segundos": 5}),
        cliente.post("/api/mesa/escenario", json={"nombre": "replicas", "intensidad": 3, "segundos": 5}),
        cliente.post("/api/mesa/parar"),
    ]
    for respuesta in respuestas:
        assert respuesta.status_code == 200, respuesta.text
        assert CLAVE not in respuesta.text
    # La clave viaja a la mesa en un encabezado, nunca en la dirección (que queda en bitácoras).
    assert all(CLAVE not in url for *_, url in con_mesa.pedidos)
    assert [clave for metodo, _, _, clave, _ in con_mesa.pedidos if metodo == "POST"] == [CLAVE] * 3


def test_el_estado_traduce_lo_que_dice_la_mesa(cliente, con_mesa):
    estado = cliente.get("/api/mesa/estado").json()
    assert estado == {
        "disponible": True, "motivo": None, "arduino_conectado": True, "temblando": True,
        "intensidad": 5, "segundos": 20, "transcurrido_s": 1.5, "fuerza_pct": 80, "motor_pct": 70,
        "escenario": "replicas", "fase": 1, "fases": 4,
    }


@pytest.mark.parametrize("cuerpo", [
    {"intensidad": 0, "segundos": 5}, {"intensidad": 11, "segundos": 5},
    {"intensidad": 3, "segundos": 2}, {"intensidad": 3, "segundos": 121},
])
def test_la_intensidad_fuera_de_rango_se_rechaza(cliente, con_mesa, cuerpo):
    assert cliente.post("/api/mesa/sismo", json=cuerpo).status_code == 422
    assert cliente.post("/api/mesa/escenario", json={"nombre": "replicas", **cuerpo}).status_code == 422
    assert [p for p in con_mesa.pedidos if p[0] == "POST"] == []


def test_un_escenario_desconocido_se_rechaza(cliente, con_mesa):
    assert cliente.post("/api/mesa/escenario", json={"nombre": "otro", "intensidad": 3, "segundos": 5}).status_code == 422
    assert con_mesa.pedidos == []


def test_mesa_que_no_responde_da_503_con_motivo(cliente, monkeypatch):
    monkeypatch.setenv("MESA_URL", "http://mesa.prueba:5000")
    monkeypatch.setenv("MESA_TOKEN", CLAVE)

    def caida(pedido):
        raise httpx.ConnectTimeout("sin respuesta", request=pedido)

    mesa.transporte = httpx.MockTransport(caida)
    estado = cliente.get("/api/mesa/estado")
    assert estado.status_code == 200
    assert estado.json()["disponible"] is False
    assert "no responde" in estado.json()["motivo"]
    orden = cliente.post("/api/mesa/sismo", json={"intensidad": 3, "segundos": 5})
    assert orden.status_code == 503
    assert "no responde" in orden.json()["detail"]
    assert CLAVE not in orden.text


def test_la_mesa_que_rechaza_la_orden_da_503_con_su_motivo(cliente, monkeypatch):
    monkeypatch.setenv("MESA_URL", "http://mesa.prueba:5000")
    monkeypatch.setenv("MESA_TOKEN", "otra")
    respuestas = {
        "/api/sismo": httpx.Response(401, json={"ok": False, "error": "clave incorrecta"}),
        "/api/parar": httpx.Response(503, json={"ok": False, "error": "Arduino no conectado"}),
        "/api/escenario": httpx.Response(404, text="<html>Not Found</html>"),
    }
    mesa.transporte = httpx.MockTransport(lambda pedido: respuestas[pedido.url.path])
    sismo = cliente.post("/api/mesa/sismo", json={"intensidad": 3, "segundos": 5})
    assert sismo.status_code == 503 and "MESA_TOKEN" in sismo.json()["detail"]
    parar = cliente.post("/api/mesa/parar")
    assert parar.status_code == 503 and "Arduino no conectado" in parar.json()["detail"]
    escenario = cliente.post("/api/mesa/escenario", json={"nombre": "lejano", "intensidad": 3, "segundos": 5})
    assert escenario.status_code == 503 and "escenarios" in escenario.json()["detail"]


def test_parar_se_reenvia_a_la_mesa(cliente, con_mesa):
    assert cliente.post("/api/mesa/sismo", json={"intensidad": 7, "segundos": 12}).json() == {"ok": True}
    assert cliente.post("/api/mesa/parar").json() == {"ok": True}
    ordenes = [(metodo, ruta, cuerpo) for metodo, ruta, cuerpo, _, _ in con_mesa.pedidos]
    assert ordenes == [
        ("POST", "/api/sismo", {"intensidad": 7, "segundos": 12}),
        ("POST", "/api/parar", {}),
    ]
