from fastapi.testclient import TestClient

from backend.app.core.config import Settings, get_settings
from backend.app.main import app, create_app


def test_health_returns_standard_success_envelope() -> None:
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "data": {
            "service": "ABC-Trans SmartFM API",
            "environment": "development",
        },
        "message": "Service is healthy",
        "error_code": None,
    }


def test_app_starts_without_supabase_credentials(monkeypatch) -> None:
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)
    get_settings.cache_clear()
    monkeypatch.setattr(
        "backend.app.main.get_settings",
        lambda: Settings(_env_file=None),
    )

    application = create_app()
    response = TestClient(application).get("/health")

    assert response.status_code == 200
    get_settings.cache_clear()
