from functools import lru_cache

from supabase import Client, create_client

from backend.app.core.config import get_settings


class SupabaseConfigurationError(RuntimeError):
    """Raised when database access is requested without configured credentials."""


@lru_cache
def get_application_supabase_client() -> Client:
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_key:
        raise SupabaseConfigurationError(
            "Supabase is not configured. Set SUPABASE_URL and SUPABASE_KEY in the server .env file."
        )
    return create_client(settings.supabase_url, settings.supabase_key)


def get_supabase_client() -> Client:
    """FastAPI dependency that can be replaced through app.dependency_overrides."""

    return get_application_supabase_client()
