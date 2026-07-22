from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from backend.app.core.exceptions import BusinessError, register_exception_handlers


class QuantityPayload(BaseModel):
    quantity: int = Field(gt=0)


def build_test_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/business-error")
    async def raise_business_error() -> None:
        raise BusinessError(409, "Order is not ready", "ORDER_NOT_READY")

    @app.post("/validate")
    async def validate_payload(payload: QuantityPayload) -> QuantityPayload:
        return payload

    @app.get("/unexpected-error")
    async def raise_unexpected_error() -> None:
        raise RuntimeError("sensitive implementation detail")

    return app


def test_business_error_uses_standard_envelope() -> None:
    response = TestClient(build_test_app()).get("/business-error")

    assert response.status_code == 409
    assert response.json() == {
        "status": "error",
        "data": None,
        "message": "Order is not ready",
        "error_code": "ORDER_NOT_READY",
    }


def test_validation_error_uses_standard_envelope() -> None:
    response = TestClient(build_test_app()).post("/validate", json={"quantity": 0})

    body = response.json()
    assert response.status_code == 422
    assert body["status"] == "error"
    assert body["message"] == "Validation failed"
    assert body["error_code"] == "VALIDATION_ERROR"
    assert isinstance(body["data"], list)


def test_http_404_uses_standard_envelope() -> None:
    response = TestClient(build_test_app()).get("/missing")

    assert response.status_code == 404
    assert response.json() == {
        "status": "error",
        "data": None,
        "message": "Not Found",
        "error_code": "NOT_FOUND",
    }


def test_unexpected_error_is_safe() -> None:
    client = TestClient(build_test_app(), raise_server_exceptions=False)
    response = client.get("/unexpected-error")

    assert response.status_code == 500
    assert response.json() == {
        "status": "error",
        "data": None,
        "message": "An unexpected error occurred",
        "error_code": "INTERNAL_SERVER_ERROR",
    }
    assert "sensitive implementation detail" not in response.text
