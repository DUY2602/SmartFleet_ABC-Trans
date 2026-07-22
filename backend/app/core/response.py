from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel

DataT = TypeVar("DataT")


class ApiResponse(BaseModel, Generic[DataT]):
    status: Literal["success", "error"]
    data: DataT | None = None
    message: str = ""
    error_code: str | None = None


def success_response(data: DataT, message: str = "") -> ApiResponse[DataT]:
    return ApiResponse(status="success", data=data, message=message, error_code=None)


def error_response(
    message: str,
    error_code: str,
    data: Any | None = None,
) -> ApiResponse[Any]:
    return ApiResponse(status="error", data=data, message=message, error_code=error_code)
