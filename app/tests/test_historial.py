"""Historial de un edificio: la serie de pruebas, sus caídas y el resumen (docs/historial.md)."""

import pytest
from fastapi.testclient import TestClient

from app.config import obtener_config
from app.main import app
from app.services import almacen, semaforo


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pulso.sqlite3"))
    obtener_config.cache_clear()
    yield TestClient(app)
    obtener_config.cache_clear()


@pytest.fixture
def torre(cliente) -> str:
    return cliente.get("/api/edificios").json()[0]["id"]


def _medir(
    cliente, edificio_id, hora, f0_hz=None, incertidumbre_hz=None, motivo_rechazo=None
) -> dict:
    """Guarda una medición sintética por la API; sin `f0_hz` va rechazada."""
    aceptada = motivo_rechazo is None
    cuerpo = {
        "edificio_id": edificio_id,
        "tomada_en": f"2026-12-12T{hora}Z",
        "origen": "sintetico",
        "demo_data": True,
        "fps_real": 30.0,
        "jitter_ms": 2.0,
        "duracion_s": 20.0,
        "golpes_validos": 5 if aceptada else 1,
        "f0_hz": f0_hz,
        "incertidumbre_hz": incertidumbre_hz,
        "calidad": 0.9 if aceptada else None,
        "aceptada": aceptada,
        "motivo_rechazo": motivo_rechazo,
    }
    respuesta = cliente.post("/api/mediciones", json=cuerpo)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _historial(cliente, edificio_id, **filtro) -> dict:
    respuesta = cliente.get(f"/api/edificios/{edificio_id}/historial", params=filtro)
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def test_historial_ordena_y_calcula_caida_desde_el_inicio(cliente, torre, monkeypatch):
    # Se guardan fuera de orden: la serie sale por hora de la medición, no por llegada.
    segunda = _medir(cliente, torre, "09:00:00", 4.1, 0.05)
    primera = _medir(cliente, torre, "08:00:00", 4.2, 0.05)
    cliente.post(
        f"/api/edificios/{torre}/linea-base", json={"medicion_id": primera["id"]}
    )
    monkeypatch.setattr(almacen, "ahora", lambda: "2026-12-12T10:30:00.000Z")
    evento = cliente.post("/api/eventos", json={"nombre": "Sismo de prueba"}).json()
    cuarta = _medir(cliente, torre, "12:00:00", 3.3, 0.06)
    tercera = _medir(cliente, torre, "11:00:00", 3.4, 0.05)

    historial = _historial(cliente, torre)
    serie = historial["serie"]
    assert [m["medicion_id"] for m in serie] == [
        primera["id"],
        segunda["id"],
        tercera["id"],
        cuarta["id"],
    ]
    assert [m["tomada_en"] for m in serie] == [
        "2026-12-12T08:00:00Z",
        "2026-12-12T09:00:00Z",
        "2026-12-12T11:00:00Z",
        "2026-12-12T12:00:00Z",
    ]
    assert [m["f0_hz"] for m in serie] == [4.2, 4.1, 3.4, 3.3]
    assert [m["incertidumbre_hz"] for m in serie] == [0.05, 0.05, 0.05, 0.06]
    assert all(m["aceptada"] and m["motivo_rechazo"] is None for m in serie)
    assert [m["evento_id"] for m in serie] == [None, None, evento["id"], evento["id"]]

    # 100 · (4.2 − f) / 4.2 contra la primera; contra la anterior, 100 · (f_ant − f) / f_ant.
    assert [m["caida_desde_inicio_pct"] for m in serie] == [0.0, 2.4, 19.0, 21.4]
    assert [m["caida_desde_anterior_pct"] for m in serie] == [None, 2.4, 17.1, 2.9]
    # 100 · √(0.05² + 0.05²) / 4.2 = 1.7; con 0.06 en la última, 1.9.
    assert [m["u_desde_inicio_pct"] for m in serie] == [None, 1.7, 1.7, 1.9]

    # El semáforo de cada momento, contra la línea base del edificio.
    assert [m["estado"]["color"] for m in serie] == ["verde", "verde", "rojo", "rojo"]
    assert serie[2]["estado"]["texto"] == "Revisar primero"
    assert serie[2]["estado"]["caida_pct"] == 19.0
    assert serie[2]["estado"]["calculado_con"] == {
        "linea_base_id": primera["id"],
        "medicion_id": tercera["id"],
    }

    resumen = historial["resumen"]
    assert resumen["primera"] == {
        "medicion_id": primera["id"],
        "tomada_en": "2026-12-12T08:00:00Z",
        "f0_hz": 4.2,
        "incertidumbre_hz": 0.05,
    }
    assert resumen["ultima"]["medicion_id"] == cuarta["id"]
    assert resumen["ultima"]["f0_hz"] == 3.3
    assert resumen["caida_total_pct"] == 21.4
    assert resumen["u_caida_total_pct"] == 1.9
    assert resumen["caida_total_hz"] == 0.9
    assert resumen["incertidumbre_caida_total_hz"] == 0.078  # √(0.05² + 0.06²)
    assert resumen["aceptadas"] == 4
    assert resumen["rechazadas"] == 0
    assert resumen["eventos_en_medio"] == 1
    assert resumen["nota"] is None
    assert [e["id"] for e in historial["eventos"]] == [evento["id"]]

    # El filtro recorta la ventana y la caída se cuenta desde la primera aceptada de la ventana.
    tarde = _historial(
        cliente, torre, desde="2026-12-12T09:00:00Z", hasta="2026-12-12T11:00:00Z"
    )
    assert [m["medicion_id"] for m in tarde["serie"]] == [segunda["id"], tercera["id"]]
    assert [m["caida_desde_inicio_pct"] for m in tarde["serie"]] == [0.0, 17.1]
    assert tarde["resumen"]["primera"]["medicion_id"] == segunda["id"]
    assert tarde["resumen"]["eventos_en_medio"] == 1
    # El estado no depende de la ventana: sigue siendo contra la línea base.
    assert tarde["serie"][1]["estado"]["caida_pct"] == 19.0
    # Otra zona horaria explícita se convierte a UTC; sin zona, 422.
    assert (
        len(_historial(cliente, torre, desde="2026-12-12T05:00:00-06:00")["serie"]) == 2
    )
    assert (
        cliente.get(
            f"/api/edificios/{torre}/historial", params={"desde": "2026-12-12T09:00:00"}
        ).status_code
        == 422
    )


def test_las_rechazadas_no_cuentan_para_la_caida(cliente, torre):
    primera = _medir(cliente, torre, "08:00:00", 4.2, 0.05)
    cliente.post(
        f"/api/edificios/{torre}/linea-base", json={"medicion_id": primera["id"]}
    )
    rechazada = _medir(
        cliente,
        torre,
        "09:00:00",
        motivo_rechazo="La cámara se movió durante la medición.",
    )
    # Una rechazada puede traer frecuencia: tampoco entra en ninguna caída.
    cuerpo_con_f0 = _medir(
        cliente, torre, "09:30:00", 2.0, 0.05, motivo_rechazo="Solo un golpe válido."
    )
    ultima = _medir(cliente, torre, "10:00:00", 3.9, 0.05)

    historial = _historial(cliente, torre)
    serie = historial["serie"]
    assert [m["medicion_id"] for m in serie] == [
        primera["id"],
        rechazada["id"],
        cuerpo_con_f0["id"],
        ultima["id"],
    ]
    assert [m["aceptada"] for m in serie] == [True, False, False, True]
    assert serie[1]["motivo_rechazo"] == "La cámara se movió durante la medición."
    assert serie[1]["f0_hz"] is None and serie[1]["incertidumbre_hz"] is None
    for marcada in serie[1:3]:
        assert marcada["caida_desde_inicio_pct"] is None
        assert marcada["caida_desde_anterior_pct"] is None
        assert marcada["u_desde_inicio_pct"] is None
        assert marcada["u_desde_anterior_pct"] is None
        # No cambia el color: sigue el de la última aceptada.
        assert marcada["estado"]["color"] == "verde"
        assert marcada["estado"]["calculado_con"]["medicion_id"] == primera["id"]

    # La anterior de la última es la primera aceptada, no la rechazada de 2.0 Hz.
    assert serie[3]["caida_desde_inicio_pct"] == 7.1
    assert serie[3]["caida_desde_anterior_pct"] == 7.1
    assert serie[3]["estado"]["color"] == "amarillo"

    resumen = historial["resumen"]
    assert resumen["aceptadas"] == 2
    assert resumen["rechazadas"] == 2
    assert resumen["primera"]["f0_hz"] == 4.2
    assert resumen["ultima"]["f0_hz"] == 3.9
    assert resumen["caida_total_pct"] == 7.1
    assert resumen["eventos_en_medio"] == 0


def test_una_subida_de_frecuencia_lleva_su_nota(cliente, torre):
    primera = _medir(cliente, torre, "08:00:00", 4.0, 0.05)
    cliente.post(
        f"/api/edificios/{torre}/linea-base", json={"medicion_id": primera["id"]}
    )
    _medir(cliente, torre, "09:00:00", 4.1, 0.05)
    _medir(cliente, torre, "10:00:00", 4.4, 0.05)

    historial = _historial(cliente, torre)
    assert [m["caida_desde_inicio_pct"] for m in historial["serie"]] == [
        0.0,
        -2.5,
        -10.0,
    ]
    resumen = historial["resumen"]
    assert resumen["caida_total_pct"] == -10.0
    assert resumen["nota"] == "la frecuencia subió; revisar la línea base"
    assert resumen["nota"] == semaforo.NOTA_FRECUENCIA_SUBIO
    # El semáforo de ese momento lleva la misma nota; nada dice que el edificio mejoró.
    assert historial["serie"][2]["estado"]["nota"] == semaforo.NOTA_FRECUENCIA_SUBIO
    assert historial["serie"][1]["estado"]["nota"] is None
    assert "mejor" not in str(historial).lower()

    # Una subida de 5 % o menos no lleva nota.
    hasta_la_segunda = _historial(cliente, torre, hasta="2026-12-12T09:00:00Z")
    assert hasta_la_segunda["resumen"]["caida_total_pct"] == -2.5
    assert hasta_la_segunda["resumen"]["nota"] is None


def test_sin_mediciones_devuelve_vacio(cliente, torre):
    historial = _historial(cliente, torre)
    assert historial["edificio_id"] == torre
    assert historial["serie"] == []
    assert historial["resumen"] is None

    # Con mediciones, pero ninguna dentro del filtro: igual.
    _medir(cliente, torre, "08:00:00", 4.2, 0.05)
    fuera = _historial(cliente, torre, desde="2026-12-12T09:00:00Z")
    assert fuera["serie"] == []
    assert fuera["resumen"] is None

    # Solo rechazadas: hay resumen, y lo que no se pudo medir es null, nunca 0.
    _medir(cliente, torre, "10:00:00", motivo_rechazo="Luz insuficiente.")
    solo_rechazadas = _historial(cliente, torre, desde="2026-12-12T09:00:00Z")[
        "resumen"
    ]
    assert solo_rechazadas["aceptadas"] == 0 and solo_rechazadas["rechazadas"] == 1
    assert solo_rechazadas["primera"] is None and solo_rechazadas["ultima"] is None
    assert solo_rechazadas["caida_total_pct"] is None
    assert solo_rechazadas["u_caida_total_pct"] is None

    falta = cliente.get("/api/edificios/edi-desconocido/historial")
    assert falta.status_code == 404
    assert falta.json() == {"detail": "No existe el edificio edi-desconocido."}
