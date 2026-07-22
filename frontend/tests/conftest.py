from collections import defaultdict
from typing import Any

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
            raise AssertionError(f"No stubbed response for {method} {path}")
        return queued.pop(0)

    def get(self, path: str, params: dict[str, Any] | None = None) -> ApiResult:
        return self._call("GET", path, params=params)

    def post(self, path: str, json: dict[str, Any] | None = None) -> ApiResult:
        return self._call("POST", path, json=json)

    def patch(self, path: str, json: dict[str, Any] | None = None) -> ApiResult:
        return self._call("PATCH", path, json=json)


@pytest.fixture
def stub_api() -> StubApiClient:
    return StubApiClient()


@pytest.fixture
def flask_app(stub_api: StubApiClient):
    return create_app(
        {
            "TESTING": True,
            "APP_ENV": "testing",
            "SECRET_KEY": "frontend-test-key",
            "CSRF_ENABLED": False,
            "API_CLIENT": stub_api,
        }
    )


@pytest.fixture
def flask_client(flask_app):
    return flask_app.test_client()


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
