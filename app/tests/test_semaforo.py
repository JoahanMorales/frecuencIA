"""Pruebas del semáforo determinista y del orden de inspección (IDEA.md §5 paso 7)."""

from app.services import semaforo
from app.services.semaforo import clasificar, ordenar

NOTA_SUBIO = "la frecuencia subió; revisar la línea base"


def test_sin_linea_base_es_gris_con_caida_nula():
    estado = clasificar(None, None, 4.2, 0.02)
    assert estado["color"] == "gris"
    assert estado["texto"] == "Sin línea base"
    assert estado["caida_pct"] is None
    assert estado["u_pct"] is None

    # Regla 1 antes que la 2: sin línea base, ni un evento abierto cambia el texto.
    con_evento = clasificar(None, None, None, None, pendiente_tras_sismo=True)
    assert con_evento["color"] == "gris"
    assert con_evento["texto"] == "Sin línea base"
    assert con_evento["caida_pct"] is None


def test_pendiente_tras_sismo_es_gris_aunque_antes_fuera_verde():
    antes = clasificar(5.0, 0.02, 4.95, 0.02)
    assert antes["color"] == "verde"

    despues = clasificar(5.0, 0.02, 4.95, 0.02, pendiente_tras_sismo=True)
    assert despues["color"] == "gris"
    assert despues["texto"] == "Pendiente de medir tras el sismo"
    assert despues["caida_pct"] is None
    assert despues["u_pct"] is None

    # Sin medición posterior al sismo tampoco conserva un rojo viejo: sigue pendiente.
    sin_medicion = clasificar(4.2, 0.02, None, None, pendiente_tras_sismo=True)
    assert sin_medicion["color"] == "gris"
    assert sin_medicion["texto"] == "Pendiente de medir tras el sismo"


def test_incertidumbre_mayor_a_5_por_ciento_es_no_concluyente():
    # Una caída de 12 % medida con ± 15 % no es verde (ni amarillo).
    estado = clasificar(5.0, 0.02, 4.4, 0.75)
    assert estado["caida_pct"] == 12.0
    assert estado["u_pct"] == 15.0
    assert estado["color"] == "gris"
    assert estado["texto"] == "Medición no concluyente"

    # Regla 3 antes que la 4: una caída enorme con incertidumbre mayor a 5 % no es rojo.
    grande = clasificar(5.0, 0.02, 3.0, 0.3)
    assert grande["caida_pct"] == 40.0
    assert grande["u_pct"] == 6.0
    assert grande["color"] == "gris"
    assert grande["texto"] == "Medición no concluyente"

    # Exactamente 5 % todavía concluye: la regla es «mayor que 5».
    en_el_limite = clasificar(5.0, 0.0, 3.0, 0.25)
    assert en_el_limite["u_pct"] == 5.0
    assert en_el_limite["color"] == "rojo"


def test_caida_de_19_por_ciento_es_rojo():
    estado = clasificar(4.2, 0.02, 3.4, 0.02)
    assert estado["caida_pct"] == 19.0
    assert estado["u_pct"] == 0.7
    assert estado["color"] == "rojo"
    assert estado["texto"] == "Revisar primero"

    # La incertidumbre se resta: 19 % con ± 4.5 % deja 14.5, que no pasa de 15.
    con_duda = clasificar(10.0, 0.0, 8.1, 0.45)
    assert con_duda["caida_pct"] == 19.0
    assert con_duda["u_pct"] == 4.5
    assert con_duda["color"] == "amarillo"

    # Exactamente 15 de margen no es rojo: la regla es «mayor que 15».
    en_el_limite = clasificar(10.0, 0.0, 8.5, 0.0)
    assert en_el_limite["caida_pct"] == 15.0
    assert en_el_limite["color"] == "amarillo"


def test_caida_de_8_por_ciento_es_amarillo():
    estado = clasificar(5.0, 0.02, 4.6, 0.02)
    assert estado["caida_pct"] == 8.0
    assert estado["color"] == "amarillo"
    assert estado["texto"] == "Revisar pronto"

    # Exactamente 5 % ya es amarillo: la regla es «mayor o igual que 5».
    en_el_limite = clasificar(10.0, 0.0, 9.5, 0.0)
    assert en_el_limite["caida_pct"] == 5.0
    assert en_el_limite["color"] == "amarillo"


def test_caida_de_2_por_ciento_es_verde():
    estado = clasificar(5.0, 0.02, 4.9, 0.02)
    assert estado["caida_pct"] == 2.0
    assert estado["color"] == "verde"
    assert estado["texto"] == "Sin cambio medible"
    assert estado["nota"] is None

    # Un cambio menor que el error de medición no es un cambio.
    dentro_del_error = clasificar(10.0, 0.0, 9.5, 0.5)
    assert dentro_del_error["caida_pct"] == 5.0
    assert dentro_del_error["u_pct"] == 5.0
    assert dentro_del_error["color"] == "verde"


def test_frecuencia_que_sube_es_verde_con_nota():
    estado = clasificar(4.0, 0.02, 4.4, 0.02)
    assert estado["caida_pct"] == -10.0
    assert estado["color"] == "verde"
    assert estado["texto"] == "Sin cambio medible"
    assert estado["nota"] == NOTA_SUBIO

    # Una subida pequeña (no pasa de 5 %) no lleva la nota.
    leve = clasificar(4.0, 0.02, 4.1, 0.02)
    assert leve["caida_pct"] == -2.5
    assert leve["color"] == "verde"
    assert leve["nota"] is None


def test_el_orden_pone_rojo_antes_y_desempata_por_uso():
    estados = [
        {"edificio_id": "verde", "color": "verde", "caida_pct": 1.0, "tipo_uso": "hospital"},
        {"edificio_id": "ama-30", "color": "amarillo", "caida_pct": 30.0, "tipo_uso": "hospital"},
        {"edificio_id": "rojo-otro", "color": "rojo", "caida_pct": 19.0, "tipo_uso": "otro"},
        {"edificio_id": "gris", "color": "gris", "caida_pct": None, "tipo_uso": "hospital"},
        {"edificio_id": "rojo-vivienda", "color": "rojo", "caida_pct": 19.0, "tipo_uso": "vivienda"},
        {"edificio_id": "rojo-25", "color": "rojo", "caida_pct": 25.0, "tipo_uso": "otro"},
        {"edificio_id": "rojo-hospital", "color": "rojo", "caida_pct": 19.0, "tipo_uso": "hospital"},
        {"edificio_id": "ama-8", "color": "amarillo", "caida_pct": 8.0, "tipo_uso": "escuela"},
        {"edificio_id": "rojo-escuela", "color": "rojo", "caida_pct": 19.0, "tipo_uso": "escuela"},
    ]
    copia = [dict(e) for e in estados]

    lista = ordenar(estados)

    assert [e["edificio_id"] for e in lista] == [
        "rojo-25",
        "rojo-hospital",
        "rojo-escuela",
        "rojo-vivienda",
        "rojo-otro",
        "ama-30",
        "ama-8",
    ]
    assert [e["prioridad"] for e in lista] == [1, 2, 3, 4, 5, 6, 7]
    assert estados == copia, "ordenar no debe modificar su entrada"


def test_los_umbrales_son_constantes_con_nombre():
    assert semaforo.UMBRAL_INCERTIDUMBRE_PCT == 5.0
    assert semaforo.UMBRAL_ROJO_PCT == 15.0
    assert semaforo.UMBRAL_AMARILLO_PCT == 5.0
    assert semaforo.UMBRAL_SUBIDA_PCT == 5.0
    assert semaforo.ORDEN_TIPO_USO == ("hospital", "escuela", "vivienda", "otro")


def test_ningun_texto_afirma_que_el_edificio_es_seguro():
    casos = [
        clasificar(None, None, None, None),
        clasificar(5.0, 0.02, 4.95, 0.02, pendiente_tras_sismo=True),
        clasificar(5.0, 0.02, 4.4, 0.75),
        clasificar(4.2, 0.02, 3.4, 0.02),
        clasificar(5.0, 0.02, 4.6, 0.02),
        clasificar(5.0, 0.02, 4.9, 0.02),
        clasificar(4.0, 0.02, 4.4, 0.02),
    ]
    for estado in casos:
        assert set(estado) == {"color", "caida_pct", "u_pct", "texto", "nota"}
        frase = f"{estado['texto']} {estado['nota'] or ''}".lower()
        assert "seguro" not in frase
        assert "dañado" not in frase


def test_sin_medicion_o_sin_incertidumbre_no_es_verde():
    # Con línea base pero sin medición que comparar no hay nada que concluir.
    sin_actual = clasificar(5.0, 0.02, None, None)
    assert sin_actual["color"] == "gris"
    assert sin_actual["texto"] == "Medición no concluyente"
    assert sin_actual["caida_pct"] is None

    # Una incertidumbre no medida no se toma como 0.
    sin_incertidumbre = clasificar(5.0, 0.02, 4.9, None)
    assert sin_incertidumbre["color"] == "gris"
    assert sin_incertidumbre["texto"] == "Medición no concluyente"
    assert sin_incertidumbre["caida_pct"] == 2.0
    assert sin_incertidumbre["u_pct"] is None
