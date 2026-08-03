import shutil
from collections import defaultdict
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from frontend import create_app
from frontend.api_client import ApiResult


class StubApiClient:
    def __init__(self) -> None:
        self.responses: dict[tuple[str, str], list[ApiResult]] = defaultdict(list)
        self.calls: list[dict[str, Any]] = []

    def queue(self, method: str, path: str, result: ApiResult) -> None:
        self.responses[(method.upper(), path)].append(result)

    def _call(self, method: str, path: str, **kwargs: Any) -> ApiResult:
        self.calls.append({"method": method, "path": path, **kwargs})
        queued = self.responses[(method, path)]
        if not queued:
            return ApiResult(
                success=False,
                status_code=404,
                data=None,
                message="Not found",
                error_code="NOT_FOUND",
            )
        return queued.pop(0)

    def get(self, path: str, params: dict[str, Any] | None = None) -> ApiResult:
        return self._call("GET", path, params=params)

    def post(self, path: str, json: dict[str, Any] | None = None) -> ApiResult:
        return self._call("POST", path, json=json)

    def patch(self, path: str, json: dict[str, Any] | None = None) -> ApiResult:
        return self._call("PATCH", path, json=json)

    def delete(self, path: str) -> ApiResult:
        return self._call("DELETE", path)


@pytest.fixture
def stub_api() -> StubApiClient:
    return StubApiClient()


@pytest.fixture
def flask_app(stub_api: StubApiClient):
    upload_dir = Path(__file__).parents[2] / "instance" / "test-pod-uploads" / uuid4().hex
    app = create_app(
        {
            "TESTING": True,
            "APP_ENV": "testing",
            "SECRET_KEY": "frontend-test-key",
            "CSRF_ENABLED": False,
            "API_CLIENT": stub_api,
            "POD_UPLOAD_DIR": str(upload_dir),
            "GOGODUK_API_KEY": "",
        }
    )
    yield app
    shutil.rmtree(upload_dir, ignore_errors=True)


@pytest.fixture
def flask_client(flask_app):
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = 100
        browser_session["user_name"] = "System Admin"
        browser_session["user_role"] = "admin"
    return client


@pytest.fixture
def customer_client(flask_app):
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = 1
        browser_session["user_name"] = "Nguyen Minh Anh"
        browser_session["user_role"] = "customer"
    return client


@pytest.fixture
def guest_client(flask_app):
    return flask_app.test_client()


@pytest.fixture
def customers_result() -> ApiResult:
    return ApiResult(
        True,
        200,
        {
            "customers": [
                {
                    "customer_id": 1,
                    "name": "Nguyen Minh Anh",
                    "email": "minhanh@example.vn",
                    "account_class": "INDIVIDUAL",
                    "credit_limit": 5000000.0,
                },
                {
                    "customer_id": 2,
                    "name": "Tran Gia Bao",
                    "email": "giabao@example.vn",
                    "account_class": "INDIVIDUAL",
                    "credit_limit": 12000000.0,
                },
                {
                    "customer_id": 3,
                    "name": "Saigon Retail Company",
                    "email": "info@saigonretail.vn",
                    "account_class": "B2B",
                    "credit_limit": 250000000.0,
                },
                {
                    "customer_id": 4,
                    "name": "Mekong Foods Distribution",
                    "email": "ops@mekongfoods.vn",
                    "account_class": "B2B",
                    "credit_limit": 500000000.0,
                },
            ]
        },
        "Customers retrieved successfully",
        None,
    )


@pytest.fixture
def branches_result() -> ApiResult:
    return ApiResult(
        True,
        200,
        {
            "branches": [
                {
                    "branch_id": 1,
                    "branch_name": "Ho Chi Minh Central",
                    "location_area": "Ho Chi Minh City",
                }
            ]
        },
        "Branches retrieved successfully",
        None,
    )
