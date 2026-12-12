"""Del video al rojo en el mapa y al informe, con la app real y sin dobles en medio (IDEA.md §4)."""

import pytest

COLORES = {"gris", "verde", "amarillo", "rojo"}


def _con_linea_base(app_viva, videos):
    """Edificio A con su línea base (video sano, 4.2 Hz) fijada por el nodo."""
    edificio = app_viva.edificios()[0]["id"]
    assert app_viva.nodo(edificio, videos["sano"], "--linea-base") == 0
    return edificio


def _ultima(app_viva, edificio):
    return app_viva.edificio(edificio)["mediciones"][-1]


def test_de_video_sano_a_verde_y_de_video_danado_a_rojo(app_viva, videos):
    a = _con_linea_base(app_viva, videos)
    base = _ultima(app_viva, a)
    assert base["aceptada"] is True and abs(base["f0_hz"] - 4.2) <= 0.05
    assert app_viva.estado(a)["color"] == "verde"

    evento = app_viva.abrir_evento()
    assert app_viva.nodo(a, videos["danado"]) == 0
    danada = _ultima(app_viva, a)
    assert danada["aceptada"] is True and abs(danada["f0_hz"] - 3.4) <= 0.05
    estado = app_viva.estado(a)
    assert estado["color"] == "rojo" and estado["texto"] == "Revisar primero"
    assert estado["prioridad"] == 1

    prioridad = app_viva.http.get(f"/api/eventos/{evento['id']}/prioridad").json()
    assert prioridad["orden"][0]["edificio_id"] == a

    informe = app_viva.http.post(f"/api/eventos/{evento['id']}/informe")
    assert informe.status_code == 201, informe.text
    assert informe.json()["redaccion"] == "plantilla"


def test_tras_abrir_el_evento_queda_pendiente_de_medir(app_viva, videos):
    a = _con_linea_base(app_viva, videos)
    app_viva.abrir_evento()
    estado = app_viva.estado(a)
    assert estado["color"] == "gris"
    assert estado["texto"] == "Pendiente de medir tras el sismo"


def test_la_medicion_compensada_ignora_el_movimiento_de_la_camara(app_viva, videos):
    a = app_viva.edificios()[0]["id"]
    assert app_viva.nodo(a, videos["camara_movil"], "--linea-base") == 0
    m = _ultima(app_viva, a)
    assert m["aceptada"] is True, m["motivo_rechazo"]
    # La señal cruda la domina la cámara (1.3 Hz); la compensada, el edificio (4.2 Hz).
    assert abs(m["f0_cruda_hz"] - 1.3) <= 0.15
    assert abs(m["f0_hz"] - 4.2) <= 0.05


def test_un_edificio_que_baja_a_3_9_hz_queda_amarillo(app_viva, videos):
    a = _con_linea_base(app_viva, videos)
    app_viva.abrir_evento()
    assert app_viva.nodo(a, videos["amarillo"]) == 0
    m = _ultima(app_viva, a)
    assert m["aceptada"] is True and abs(m["f0_hz"] - 3.9) <= 0.05
    assert app_viva.estado(a)["color"] == "amarillo"


def test_una_medicion_rechazada_no_cambia_el_estado(app_viva, videos):
    a = _con_linea_base(app_viva, videos)
    antes = app_viva.estado(a)
    assert antes["color"] == "verde"
    # Un solo golpe: el nodo la envía rechazada, con su motivo.
    assert app_viva.nodo(a, videos["un_golpe"]) == 0
    m = _ultima(app_viva, a)
    assert m["aceptada"] is False
    assert m["motivo_rechazo"]
    despues = app_viva.estado(a)
    assert despues["color"] == antes["color"]
    assert despues["calculado_con"] == antes["calculado_con"]


def test_el_informe_usa_las_cifras_de_las_mediciones(app_viva, videos):
    a = _con_linea_base(app_viva, videos)
    base = _ultima(app_viva, a)
    evento = app_viva.abrir_evento()
    assert app_viva.nodo(a, videos["danado"]) == 0
    actual = _ultima(app_viva, a)

    r = app_viva.http.post(f"/api/eventos/{evento['id']}/informe")
    assert r.status_code == 201, r.text
    informe = r.json()
    assert informe["redaccion"] == "plantilla"
    renglon = informe["orden"][0]
    assert renglon["edificio_id"] == a and renglon["color"] == "rojo"
    assert renglon["f_base_hz"] == base["f0_hz"]
    assert renglon["f_actual_hz"] == actual["f0_hz"]
    esperada = round(100 * (base["f0_hz"] - actual["f0_hz"]) / base["f0_hz"], 1)
    assert renglon["caida_pct"] == pytest.approx(esperada, abs=0.05)
    # Lo que se lee en el texto son esas mismas cifras, no otras.
    assert f"{renglon['caida_pct']:.1f}" in renglon["porque"]
    assert "umbrales de demostración, sin calibrar" in informe["texto"]
    assert informe["aviso_tamizaje"]
