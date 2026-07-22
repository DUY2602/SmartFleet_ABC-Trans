import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from backend.app.core.response import error_response

logger = logging.getLogger(__name__)


class BusinessError(Exception):
    def __init__(self, status_code: int, message: str, error_code: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.error_code = error_code


def _error_json(
    *, status_code: int, message: str, error_code: str, data: Any | None = None
) -> JSONResponse:
    envelope = error_response(message=message, error_code=error_code, data=data)
    return JSONResponse(status_code=status_code, content=jsonable_encoder(envelope))


async def business_error_handler(_request: Request, exc: BusinessError) -> JSONResponse:
    return _error_json(
        status_code=exc.status_code,
        message=exc.message,
        error_code=exc.error_code,
    )


async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    return _error_json(
        status_code=422,
        message="Validation failed",
        error_code="VALIDATION_ERROR",
        data=jsonable_encoder(exc.errors()),
    )


async def http_error_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "HTTP request failed"
    error_code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
    return _error_json(
        status_code=exc.status_code,
        message=message,
        error_code=error_code,
    )


async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error while processing %s %s", request.method, request.url.path)
    return _error_json(
        status_code=500,
        message="An unexpected error occurred",
        error_code="INTERNAL_SERVER_ERROR",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(BusinessError, business_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(HTTPException, http_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
