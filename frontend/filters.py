from datetime import datetime
from decimal import Decimal, InvalidOperation

STATUS_LABELS = {
    "PENDING_APPROVAL": "Pending assessment",
    "PENDING_CLARIFICATION": "Clarification required",
    "APPROVED_PENDING_PAYMENT": "Approved - awaiting payment",
    "CONFIRMED_FOR_DISPATCH": "Confirmed for dispatch",
    "DISPATCHED": "Dispatched",
    "COMPLETED": "Completed",
    "REJECTED": "Rejected",
    "PENDING": "Pending",
    "PAID": "Paid",
    "FAILED": "Failed",
    "PICKED_UP": "Picked up",
    "IN_TRANSIT": "In transit",
    "DELIVERED": "Delivered",
    "DELIVERY_FAILED": "Delivery failed",
    "LIVE": "Live",
}


def format_datetime(value: object) -> str:
    if value in {None, ""}:
        return "Not available"
    try:
        if isinstance(value, datetime):
            parsed = value
        else:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        zone = parsed.tzname() or "time zone unspecified"
        return f"{parsed:%d %b %Y, %H:%M} {zone}"
    except (TypeError, ValueError):
        return str(value)


def format_number(value: object) -> str:
    if value in {None, ""}:
        return "-"
    try:
        rendered = format(Decimal(str(value)), "f")
        return rendered.rstrip("0").rstrip(".") if "." in rendered else rendered
    except (InvalidOperation, TypeError, ValueError):
        return str(value)


METHOD_LABELS = {
    "GATEWAY": "Gateway",
    "COD": "Cash on delivery",
    "POSTPAID": "Postpaid",
}


def method_label(value: object) -> str:
    """Payment method names are acronyms, so title-casing them produces "Cod"."""
    if value in {None, ""}:
        return "Not selected"
    text = str(value).strip().upper()
    return METHOD_LABELS.get(text, text.replace("_", " ").capitalize())


def status_label(value: object) -> str:
    if value in {None, ""}:
        return "Unknown"
    text = str(value)
    return STATUS_LABELS.get(text, text.replace("_", " ").title())
