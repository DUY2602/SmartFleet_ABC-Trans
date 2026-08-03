from typing import Any

import pytest
import requests

from frontend.api_client import ApiClient


class FakeResponse:
    def __init__(self, status_code: int, payload: Any = None, json_error: bool = False) -> None:
        self.status_code = status_code
        self.payload = payload
        self.json_error = json_error

    def json(self) -> Any:
        if self.json_error:
            raise ValueError("malformed body")
        return self.payload


class RecordingSession:
    def __init__(self, response: FakeResponse | Exception) -> None:
        self.response = response
        self.calls: list[dict[str, Any]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append({"method": method, "url": url, **kwargs})
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def envelope(status: str = "success", data: Any = None, message: str = "OK", code=None) -> dict:
    return {"status": status, "data": data, "message": message, "error_code": code}


@pytest.mark.parametrize(
    ("method", "status_code"),
    [("get", 200), ("post", 201), ("patch", 200), ("delete", 200)],
)
def test_successful_methods_parse_envelope(method: str, status_code: int) -> None:
    session = RecordingSession(FakeResponse(status_code, envelope(data={"id": 1})))
    client = ApiClient("http://api.test", session=session)

    result = getattr(client, method)("/api/v1/resource")

    assert result.success is True
    assert result.status_code == status_code
    assert result.data == {"id": 1}


def test_business_error_preserves_backend_fields() -> None:
    session = RecordingSession(
        FakeResponse(
            409,
            envelope("error", None, "Order is not assessable", "ORDER_NOT_ASSESSABLE"),
        )
    )

    result = ApiClient("http://api.test", session=session).post("/orders/1/assess")

    assert result.success is False
    assert result.status_code == 409
    assert result.message == "Order is not assessable"
    assert result.error_code == "ORDER_NOT_ASSESSABLE"


def test_validation_error_preserves_detail_data() -> None:
    details = [{"loc": ["body", "name"], "msg": "Field required"}]
    session = RecordingSession(
        FakeResponse(422, envelope("error", details, "Validation failed", "VALIDATION_ERROR"))
    )

    result = ApiClient("http://api.test", session=session).post("/customers")

    assert result.data == details
    assert result.error_code == "VALIDATION_ERROR"


def test_connection_failure_returns_safe_result() -> None:
    session = RecordingSession(requests.ConnectionError("private host detail"))

    result = ApiClient("http://secret.internal", session=session).get("/orders")

    assert result.error_code == "BACKEND_UNAVAILABLE"
    assert "secret.internal" not in result.message
    assert "private host" not in result.message


def test_timeout_returns_distinct_result() -> None:
    result = ApiClient("http://api.test", session=RecordingSession(requests.Timeout("late"))).get(
        "/orders"
    )

    assert result.error_code == "BACKEND_TIMEOUT"
    assert result.status_code is None


def test_malformed_json_is_rejected() -> None:
    result = ApiClient(
        "http://api.test", session=RecordingSession(FakeResponse(502, json_error=True))
    ).get("/orders")

    assert result.error_code == "INVALID_BACKEND_RESPONSE"


@pytest.mark.parametrize(
    "payload",
    [{"detail": "not an envelope"}, ["unexpected"], None],
)
def test_non_envelope_json_is_rejected(payload: Any) -> None:
    result = ApiClient("http://api.test", session=RecordingSession(FakeResponse(200, payload))).get(
        "/orders"
    )

    assert result.error_code == "INVALID_BACKEND_RESPONSE"


def test_timeout_value_is_applied() -> None:
    session = RecordingSession(FakeResponse(200, envelope()))
    ApiClient("http://api.test", timeout=4.5, session=session).get("/health")

    assert session.calls[0]["timeout"] == 4.5


def test_base_url_join_avoids_duplicate_slashes() -> None:
    session = RecordingSession(FakeResponse(200, envelope()))
    ApiClient("http://api.test///", session=session).get("/api/v1/orders")

    assert session.calls[0]["url"] == "http://api.test/api/v1/orders"
