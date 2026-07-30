import hashlib
import logging
from collections.abc import Callable
from typing import Any, Protocol

from backend.app.core.exceptions import BusinessError

logger = logging.getLogger(__name__)

_PASSWORD_SALT = "abc-trans-smartfm"


class SupabaseClientProtocol(Protocol):
    def table(self, table_name: str) -> Any: ...


def _database_operation(description: str, operation: Callable[[], Any]) -> Any:
    try:
        return operation()
    except BusinessError:
        raise
    except Exception as exc:
        logger.exception("Database operation failed while %s", description)
        raise BusinessError(500, "A database operation failed", "DATABASE_ERROR") from exc


def _response_data(response: Any) -> Any:
    return getattr(response, "data", None)


def _rows(response: Any) -> list[dict[str, Any]]:
    data = _response_data(response)
    if data is None:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    raise TypeError("Supabase response data must be a list or object")


def _hash_password(password: str) -> str:
    return hashlib.sha256((_PASSWORD_SALT + password).encode()).hexdigest()


def _select_one(
    client: SupabaseClientProtocol,
    table_name: str,
    id_column: str,
    value: Any,
) -> dict[str, Any] | None:
    response = _database_operation(
        f"reading {table_name}",
        lambda: client.table(table_name).select("*").eq(id_column, value).limit(1).execute(),
    )
    rows = _database_operation(f"decoding {table_name}", lambda: _rows(response))
    return rows[0] if rows else None


def login(
    client: SupabaseClientProtocol, email: str, password: str
) -> dict[str, Any]:
    email_lower = email.strip().lower()

    profile = _select_one(client, "profiles", "email", email_lower)
    if profile is not None:
        if profile.get("password_hash") != _hash_password(password):
            raise BusinessError(401, "Incorrect password", "INVALID_CREDENTIALS")
        return {
            "user_id": profile["customer_id"],
            "name": profile["name"],
            "role": profile["role"],
        }

    driver = _select_one(client, "drivers", "email", email_lower)
    if driver is not None:
        if driver.get("password_hash") != _hash_password(password):
            raise BusinessError(401, "Incorrect password", "INVALID_CREDENTIALS")
        return {
            "user_id": driver["driver_id"],
            "name": driver["full_name"],
            "role": "driver",
            "driver_id": driver["driver_id"],
        }

    raise BusinessError(404, "Account not found", "ACCOUNT_NOT_FOUND")
