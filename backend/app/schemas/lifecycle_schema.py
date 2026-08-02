from pydantic import BaseModel, Field

from backend.app.schemas.order_schema import (
    AssessmentReadResponse,
    OrderDispatchResponse,
    OrderPaymentResponse,
    OrderResponse,
    OrderTrackingResponse,
)


class OrderLifecycleResponse(BaseModel):
    order: OrderResponse
    assessment: AssessmentReadResponse | None = None
    payment: OrderPaymentResponse = Field(default_factory=OrderPaymentResponse)
    dispatch: OrderDispatchResponse = Field(default_factory=OrderDispatchResponse)
    tracking: OrderTrackingResponse = Field(default_factory=OrderTrackingResponse)


class OrderLifecycleListData(BaseModel):
    lifecycles: list[OrderLifecycleResponse]


__all__ = ["OrderLifecycleListData", "OrderLifecycleResponse"]
