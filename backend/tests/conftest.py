import pytest
from fastapi.testclient import TestClient

from backend.app.core.supabase_client import get_supabase_client
from backend.app.main import app
from backend.tests.fakes.fake_supabase import FakeSupabase


@pytest.fixture
def fake_supabase() -> FakeSupabase:
    return FakeSupabase.seeded()


@pytest.fixture
def api_client(fake_supabase: FakeSupabase):
    app.dependency_overrides[get_supabase_client] = lambda: fake_supabase
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.pop(get_supabase_client, None)
