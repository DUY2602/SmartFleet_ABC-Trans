from frontend.config import _fastapi_url


def test_fastapi_url_prefers_explicit_public_url(monkeypatch):
    monkeypatch.setenv("FASTAPI_URL", "https://api.example.test/")
    monkeypatch.setenv("FASTAPI_HOSTPORT", "private-api:10000")

    assert _fastapi_url() == "https://api.example.test"


def test_fastapi_url_supports_render_private_hostport(monkeypatch):
    monkeypatch.delenv("FASTAPI_URL", raising=False)
    monkeypatch.setenv("FASTAPI_HOSTPORT", "private-api:10000")

    assert _fastapi_url() == "http://private-api:10000"


def test_fastapi_url_keeps_local_default(monkeypatch):
    monkeypatch.delenv("FASTAPI_URL", raising=False)
    monkeypatch.delenv("FASTAPI_HOSTPORT", raising=False)

    assert _fastapi_url() == "http://127.0.0.1:8000"
