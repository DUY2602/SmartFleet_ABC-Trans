from typing import Any

from pydantic import AwareDatetime, BaseModel, Field, field_validator

from backend.app.core.enums import AccountClass, AssessmentOutcome, OrderStatus

SUPPORTED_SERVICE_TYPES = {"STANDARD", "EXPRESS"}


class CustomerCreateRequest(BaseModel):
    name: str
    account_class: AccountClass
    credit_limit: float = Field(default=0, ge=0)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Customer name must not be blank")
        return normalized


class CustomerResponse(BaseModel):
    customer_id: int
    name: str
    account_class: AccountClass
    credit_limit: float
    created_at: AwareDatetime
    updated_at: AwareDatetime


class BranchResponse(BaseModel):
    branch_id: int
    branch_name: str
    location_area: str
    created_at: AwareDatetime
    updated_at: AwareDatetime


class BranchListData(BaseModel):
    branches: list[BranchResponse]


GOODS_TYPES = {"DOCUMENT", "ELECTRONICS", "FURNITURE", "FOOD", "OTHER"}


class SearchCriteriaRequest(BaseModel):
    pickup_location: str
    dropoff_location: str
    weight_kg: float = Field(gt=0)
    volume_m3: float = Field(gt=0)
    service_type: str | None = None
    goods_type: str | None = None

    @field_validator("goods_type")
    @classmethod
    def normalize_goods_type(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if not normalized:
            return None
        if normalized not in GOODS_TYPES:
            raise ValueError(f"Goods type must be one of: {', '.join(sorted(GOODS_TYPES))}")
        return normalized

    @field_validator("pickup_location", "dropoff_location")
    @classmethod
    def normalize_required_location(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Location must not be blank")
        return normalized

    @field_validator("service_type")
    @classmethod
    def normalize_service_type(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if not normalized:
            return None
        if normalized not in SUPPORTED_SERVICE_TYPES:
            raise ValueError("Service type must be STANDARD or EXPRESS")
        return normalized


class OrderCreateRequest(BaseModel):
    customer_id: int = Field(gt=0)
    origin_branch_id: int = Field(gt=0)
    search_criteria: SearchCriteriaRequest


class OrderResponse(BaseModel):
    order_id: int
    customer_id: int
    origin_branch_id: int
    status: OrderStatus
    search_criteria_snapshot: dict[str, Any]
    pickup_location_extracted: str | None
    created_at: AwareDatetime
    updated_at: AwareDatetime


class OrderListData(BaseModel):
    orders: list[OrderResponse]


class AssessmentResponse(BaseModel):
    assessment_id: int
    order_id: int
    outcome: AssessmentOutcome
    reason: str | None
    order_status_after: OrderStatus
    created_at: AwareDatetime


class AssessmentReadResponse(BaseModel):
    assessment_id: int
    order_id: int
    outcome: AssessmentOutcome
    reason: str | None
    created_at: AwareDatetime


class OrderCompletionResponse(BaseModel):
    order_id: int
    status: OrderStatus


__all__ = [
    "AssessmentReadResponse",
    "AssessmentResponse",
    "BranchListData",
    "BranchResponse",
    "CustomerCreateRequest",
    "CustomerResponse",
    "OrderCompletionResponse",
    "OrderCreateRequest",
    "OrderListData",
    "OrderResponse",
    "SearchCriteriaRequest",
]
