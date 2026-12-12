from fastapi.testclient import TestClient

from app.config import Config
from app.main import app


def test_health_responde_ok() -> None:
    respuesta = TestClient(app).get("/api/health")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok"}


def test_config_lee_demo_mode_del_entorno(monkeypatch) -> None:
    monkeypatch.setenv("DEMO_MODE", "true")
    assert Config(_env_file=None).demo_mode is True
    monkeypatch.setenv("DEMO_MODE", "false")
    assert Config(_env_file=None).demo_mode is False
