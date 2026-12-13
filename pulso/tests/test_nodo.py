"""Nodo de campo: mide un video y envía solo números a la API (transporte falso de httpx)."""

import json

import httpx
import pytest

from pulso import nodo
from pulso.sintetico import escribir_video, generar, parametros_caso
from pulso.zonas import guardar

CAMPOS_DEL_CONTRATO = {
    "edificio_id", "tomada_en", "origen", "demo_data", "fps_real", "jitter_ms", "duracion_s",
    "golpes_validos", "f0_hz", "incertidumbre_hz", "calidad", "aceptada", "motivo_rechazo",
    "f0_cruda_hz", "por_piso", "espectro", "camara",
}

MEDICION_FALSA = {
    "f0_hz": 4.2, "incertidumbre_hz": 0.03, "calidad": 0.9, "golpes_validos": 5, "aceptada": True,
    "motivo_rechazo": None, "f0_cruda_hz": 1.3, "fps_real": 30.0, "jitter_ms": 2.0, "duracion_s": 20.0,
    "por_piso": [{"piso": 1, "f_hz": 4.2, "amplitud_px": 0.4}],
    "espectro": {"frecuencias_hz": [1.0, 4.2], "cruda": [1.0, 0.1], "compensada": [0.1, 1.0]},
}


class ApiFalsa:
    """Transporte falso: guarda lo que le llega y responde como el contrato."""

    def __init__(self, base=None, caida=False):
        self.base = base  # f0 de la línea base del edificio, o None
        self.caida = caida
        self.peticiones = []

    def __call__(self, peticion: httpx.Request) -> httpx.Response:
        if self.caida:
            raise httpx.ConnectError("sin red", request=peticion)
        cuerpo = json.loads(peticion.content) if peticion.content else None
        self.peticiones.append((peticion.method, peticion.url.path, cuerpo))
        if peticion.method == "GET" and peticion.url.path == "/api/edificios/edi-a":
            if self.base is None:
                return httpx.Response(200, json={"id": "edi-a", "linea_base_id": None, "mediciones": []})
            return httpx.Response(200, json={
                "id": "edi-a", "linea_base_id": "med-base",
                "mediciones": [{"id": "med-base", "aceptada": True, "f0_hz": self.base}],
            })
        if peticion.method == "POST" and peticion.url.path == "/api/mediciones":
            return httpx.Response(201, json={**cuerpo, "id": "med-1", "evento_id": None})
        if peticion.method == "POST" and peticion.url.path == "/api/edificios/edi-a/linea-base":
            return httpx.Response(200, json={"id": "edi-a", "linea_base_id": cuerpo["medicion_id"]})
        return httpx.Response(404, json={"detail": "No existe."})

    def transporte(self):
        return httpx.MockTransport(self)

    def posts(self, ruta="/api/mediciones"):
        return [c for m, r, c in self.peticiones if m == "POST" and r == ruta]


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    """Un video real de archivo medido de punta a punta con la API falsa."""
    carpeta = tmp_path_factory.mktemp("campo")
    video = generar(parametros_caso("sano", semilla=41))
    ruta, _ = escribir_video(video, carpeta / "torre.mp4")
    guardar(video.verdad["zonas"], carpeta / "torre.zonas.json")
    api = ApiFalsa(base=None)
    codigo = nodo.main(
        ["--edificio", "edi-a", "--archivo", str(ruta), "--api", "http://api.prueba",
         "--pendientes", str(carpeta / "pendientes")],
        transporte=api.transporte(),
    )
    return codigo, api


def test_mide_un_archivo_y_envia_la_medicion(corrida):
    codigo, api = corrida
    assert codigo == 0
    # Antes de medir pide la línea base del edificio.
    assert api.peticiones[0][:2] == ("GET", "/api/edificios/edi-a")
    (cuerpo,) = api.posts()
    assert cuerpo["edificio_id"] == "edi-a"
    assert cuerpo["origen"] == "archivo"
    assert cuerpo["demo_data"] is False
    assert cuerpo["aceptada"] is True, cuerpo["motivo_rechazo"]
    assert abs(cuerpo["f0_hz"] - 4.2) <= 0.1
    assert cuerpo["tomada_en"].endswith("Z")


def test_el_cuerpo_enviado_no_contiene_imagenes(corrida):
    _, api = corrida
    (cuerpo,) = api.posts()
    assert set(cuerpo) <= CAMPOS_DEL_CONTRATO
    texto = json.dumps(cuerpo)
    assert len(texto) < 30_000
    for prohibido in ("base64", "data:image", "jpeg", "png", "cuadros"):
        assert prohibido not in texto.lower()

    def hojas(valor):
        if isinstance(valor, dict):
            for v in valor.values():
                yield from hojas(v)
        elif isinstance(valor, list):
            for v in valor:
                yield from hojas(v)
        else:
            yield valor

    assert all(not isinstance(h, str) or len(h) < 300 for h in hojas(cuerpo))
    assert all(isinstance(h, (str, int, float, bool, type(None))) for h in hojas(cuerpo))


def test_guarda_local_si_la_api_no_responde(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(nodo, "medir", lambda *a, **k: dict(MEDICION_FALSA))
    caida = ApiFalsa(caida=True)
    argumentos = ["--edificio", "edi-a", "--sintetico", "sano", "--api", "http://api.prueba",
                  "--pendientes", str(tmp_path)]
    codigo = nodo.main(argumentos, transporte=caida.transporte())
    guardadas = list(tmp_path.glob("*.json"))
    assert codigo != 0
    assert len(guardadas) == 1
    assert "--reenviar" in capsys.readouterr().out
    guardada = json.loads(guardadas[0].read_text(encoding="utf-8"))
    assert guardada["cuerpo"]["f0_hz"] == 4.2

    # Con la API de vuelta, --reenviar la manda y la quita de la carpeta.
    viva = ApiFalsa()
    assert nodo.main(["--reenviar", "--api", "http://api.prueba", "--pendientes", str(tmp_path)],
                     transporte=viva.transporte()) == 0
    assert len(viva.posts()) == 1
    assert list(tmp_path.glob("*.json")) == []


def test_linea_base_llama_a_la_ruta_de_linea_base(tmp_path, monkeypatch):
    monkeypatch.setattr(nodo, "medir", lambda *a, **k: dict(MEDICION_FALSA))
    api = ApiFalsa()
    codigo = nodo.main(["--edificio", "edi-a", "--sintetico", "sano", "--linea-base",
                        "--api", "http://api.prueba", "--pendientes", str(tmp_path)],
                       transporte=api.transporte())
    assert codigo == 0
    assert api.posts("/api/edificios/edi-a/linea-base") == [{"medicion_id": "med-1"}]
    # Lo sintético sale marcado como tal.
    (cuerpo,) = api.posts()
    assert cuerpo["origen"] == "sintetico" and cuerpo["demo_data"] is True


def test_la_linea_base_del_edificio_acota_la_busqueda(tmp_path, monkeypatch):
    vistos = {}

    def falsa(fuente, zonas, **opciones):
        vistos.update(opciones)
        return dict(MEDICION_FALSA)

    monkeypatch.setattr(nodo, "medir", falsa)
    api = ApiFalsa(base=4.2)
    nodo.main(["--edificio", "edi-a", "--sintetico", "danado", "--api", "http://api.prueba",
               "--pendientes", str(tmp_path)], transporte=api.transporte())
    assert vistos["f_base_hz"] == 4.2


def test_una_medicion_sin_cuadros_no_se_envia(tmp_path, monkeypatch, capsys):
    vacia = {**MEDICION_FALSA, "aceptada": False, "motivo_rechazo": "llegaron 3 cuadros",
             "fps_real": None, "jitter_ms": None, "duracion_s": 0.0, "f0_hz": None}
    monkeypatch.setattr(nodo, "medir", lambda *a, **k: dict(vacia))
    api = ApiFalsa()
    codigo = nodo.main(["--edificio", "edi-a", "--sintetico", "sano", "--api", "http://api.prueba",
                        "--pendientes", str(tmp_path)], transporte=api.transporte())
    assert codigo != 0
    assert api.posts() == []
    assert "llegaron 3 cuadros" in capsys.readouterr().out
