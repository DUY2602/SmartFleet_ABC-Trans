from decimal import Decimal
from typing import Any

from pydantic import AwareDatetime, BaseModel

from backend.app.core.enums import AccountClass, AssessmentOutcome, OrderStatus


class Customer(BaseModel):
    customer_id: int
    name: str
    email: str
    account_class: AccountClass
    credit_limit: Decimal
    created_at: AwareDatetime
    updated_at: AwareDatetime


class Branch(BaseModel):
    branch_id: int
    branch_name: str
    location_area: str
    created_at: AwareDatetime
    updated_at: AwareDatetime


class Order(BaseModel):
    order_id: int
    customer_id: int
    origin_branch_id: int
    status: OrderStatus
    search_criteria_snapshot: dict[str, Any]
    pickup_location_extracted: str | None = None
    created_at: AwareDatetime
    updated_at: AwareDatetime


class OrderAssessment(BaseModel):
    assessment_id: int
    order_id: int
    outcome: AssessmentOutcome
    reason: str | None
    estimated_price: Decimal | None
    created_at: AwareDatetime


__all__ = ["Branch", "Customer", "Order", "OrderAssessment"]
