from fastapi import APIRouter

from backend.app.api import (
    auth_routes,
    dispatch_routes,
    lifecycle_routes,
    order_routes,
    payment_routes,
    tracking_routes,
)

api_router = APIRouter()
api_router.include_router(order_routes.router)
api_router.include_router(lifecycle_routes.router)
api_router.include_router(payment_routes.router)
api_router.include_router(dispatch_routes.router)
api_router.include_router(tracking_routes.router)
api_router.include_router(auth_routes.router)
