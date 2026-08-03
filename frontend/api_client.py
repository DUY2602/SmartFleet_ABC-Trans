from dataclasses import dataclass
from typing import Any

import requests


@dataclass(frozen=True)
class ApiResult:
    success: bool
    status_code: int | None
    data: dict[str, Any] | list[Any] | None
    message: str
    error_code: str | None


class ApiClient:
    def __init__(
        self,
        base_url: str,
        timeout: float = 10,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or requests.Session()

    def get(self, path: str, params: dict[str, Any] | None = None) -> ApiResult:
        return self._request("GET", path, params=params)

    def post(self, path: str, json: dict[str, Any] | None = None) -> ApiResult:
        return self._request("POST", path, json=json)

    def patch(self, path: str, json: dict[str, Any] | None = None) -> ApiResult:
        return self._request("PATCH", path, json=json)

    def delete(self, path: str) -> ApiResult:
        return self._request("DELETE", path)

    def _request(self, method: str, path: str, **kwargs: Any) -> ApiResult:
        url = f"{self.base_url}/{path.lstrip('/')}"
        try:
            response = self.session.request(method, url, timeout=self.timeout, **kwargs)
        except requests.Timeout:
            return ApiResult(
                success=False,
                status_code=None,
                data=None,
                message="The backend service took too long to respond. Please try again.",
                error_code="BACKEND_TIMEOUT",
            )
        except requests.RequestException:
            return ApiResult(
                success=False,
                status_code=None,
                data=None,
                message="The backend service is currently unavailable. Please try again later.",
                error_code="BACKEND_UNAVAILABLE",
            )

        try:
            payload = response.json()
        except (TypeError, ValueError):
            return self._invalid_response(response.status_code)

        if not self._is_envelope(payload):
            return self._invalid_response(response.status_code)

        if payload["status"] == "success" and 200 <= response.status_code < 300:
            return ApiResult(
                success=True,
                status_code=response.status_code,
                data=payload["data"],
                message=payload["message"],
                error_code=None,
            )
        if payload["status"] == "error":
            return ApiResult(
                success=False,
                status_code=response.status_code,
                data=payload["data"],
                message=payload["message"],
                error_code=payload["error_code"],
            )
        return self._invalid_response(response.status_code)

    @staticmethod
    def _is_envelope(payload: Any) -> bool:
        return (
            isinstance(payload, dict)
            and payload.get("status") in {"success", "error"}
            and isinstance(payload.get("message"), str)
            and (payload.get("error_code") is None or isinstance(payload.get("error_code"), str))
            and "data" in payload
        )

    @staticmethod
    def _invalid_response(status_code: int | None) -> ApiResult:
        return ApiResult(
            success=False,
            status_code=status_code,
            data=None,
            message="The backend returned an invalid response. Please try again later.",
            error_code="INVALID_BACKEND_RESPONSE",
        )
