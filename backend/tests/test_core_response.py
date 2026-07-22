from backend.app.core.response import error_response, success_response


def test_success_response_uses_contract() -> None:
    response = success_response({"item_id": 1}, "Created")

    assert response.model_dump() == {
        "status": "success",
        "data": {"item_id": 1},
        "message": "Created",
        "error_code": None,
    }


def test_error_response_uses_contract() -> None:
    response = error_response("Resource not found", "NOT_FOUND")

    assert response.model_dump() == {
        "status": "error",
        "data": None,
        "message": "Resource not found",
        "error_code": "NOT_FOUND",
    }
