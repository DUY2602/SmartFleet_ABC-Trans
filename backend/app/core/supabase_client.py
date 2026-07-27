from supabase import Client, create_client

from backend.app.core.config import get_settings


class SupabaseConfigurationError(RuntimeError):
    """Raised when database access is requested without configured credentials."""


def get_application_supabase_client() -> Client:
    settings = get_settings()
    supabase_key = settings.supabase_service_role_key or settings.supabase_key
    if not settings.supabase_url or not supabase_key:
        raise SupabaseConfigurationError(
            "Supabase is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY "
            "(or SUPABASE_KEY) in the server .env file."
        )
    return create_client(settings.supabase_url, supabase_key)


def get_supabase_client() -> Client:
    """FastAPI dependency that can be replaced through app.dependency_overrides."""

    return get_application_supabase_client()


def _clear_client_cache() -> None:
    return None


get_application_supabase_client.cache_clear = _clear_client_cache  # type: ignore[attr-defined]
