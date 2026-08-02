from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, field_validator
from supabase import Client

from backend.app.core.response import ApiResponse, success_response
from backend.app.core.supabase_client import get_supabase_client
from backend.app.services import auth_service

router = APIRouter()

SupabaseDependency = Annotated[Client, Depends(get_supabase_client)]


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if "@" not in normalized or "." not in normalized:
            raise ValueError("A valid email is required")
        return normalized

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value:
            raise ValueError("Password is required")
        return value


class LoginResponse(BaseModel):
    user_id: int
    name: str
    role: str
    driver_id: int | None = None


@router.post(
    "/auth/login",
    response_model=ApiResponse[LoginResponse],
    tags=["Auth"],
    summary="Authenticate a user",
)
def login(request: LoginRequest, client: SupabaseDependency) -> ApiResponse[LoginResponse]:
    result = auth_service.login(client, request.email, request.password)
    return success_response(
        LoginResponse(**result),
        "Login successful",
    )
