from types import SimpleNamespace

import pytest

from backend.app.core.config import Settings
from backend.app.core.supabase_client import (
    SupabaseConfigurationError,
    get_application_supabase_client,
    get_supabase_client,
)


def test_settings_have_safe_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.app_name == "ABC-Trans SmartFM API"
    assert settings.app_env == "development"
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.backend_host == "127.0.0.1"
    assert settings.backend_port == 8000
    assert settings.frontend_url == "http://127.0.0.1:5000"


def test_supabase_dependency_fails_only_when_invoked(monkeypatch) -> None:
    get_application_supabase_client.cache_clear()
    monkeypatch.setattr(
        "backend.app.core.supabase_client.get_settings",
        lambda: SimpleNamespace(
            supabase_url=None, supabase_service_role_key=None, supabase_key=None
        ),
    )

    with pytest.raises(
        SupabaseConfigurationError,
        match="SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY",
    ):
        get_supabase_client()

    get_application_supabase_client.cache_clear()
