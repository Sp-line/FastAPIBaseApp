from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi import status

from app.constants.messages.db import DBErrorMessage
from app.exceptions.db import CheckError
from app.exceptions.db import DeleteError
from app.exceptions.db import ExclusionError
from app.exceptions.db import ObjectNotFoundError
from app.exceptions.db import RelatedObjectNotFoundError
from app.exceptions.db import UniqueError
from app.exceptions.db import UniqueFieldError
from tests.factories.integrity_error import build_integrity_error

if TYPE_CHECKING:
    from httpx import AsyncClient


@pytest.mark.parametrize(
    ("error", "expected_status", "expected_detail"),
    [
        (
            ObjectNotFoundError("widgets", obj_id=1),
            status.HTTP_404_NOT_FOUND,
            DBErrorMessage.NOT_FOUND,
        ),
        (
            UniqueFieldError("accounts", "email"),
            status.HTTP_409_CONFLICT,
            "Resource with this email already exists.",
        ),
        (
            UniqueError("memberships", ("account_id", "team")),
            status.HTTP_409_CONFLICT,
            "Resource with these fields already exists: account_id, team.",
        ),
        (
            RelatedObjectNotFoundError("memberships", "account_id"),
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Related resource for field 'account_id' not found.",
        ),
        (
            DeleteError("accounts", "invoices"),
            status.HTTP_409_CONFLICT,
            DBErrorMessage.DELETE_CONSTRAINT,
        ),
        (
            ExclusionError("bookings", ("period",)),
            status.HTTP_409_CONFLICT,
            DBErrorMessage.EXCLUSION_CONSTRAINT,
        ),
        (
            CheckError("accounts", "balance >= 0"),
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            DBErrorMessage.CHECK_CONSTRAINT,
        ),
        (
            build_integrity_error(),
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            DBErrorMessage.INTEGRITY_ERROR,
        ),
    ],
    ids=[
        "object_not_found",
        "unique_field",
        "unique",
        "related_object_not_found",
        "delete",
        "exclusion",
        "check",
        "unhandled_integrity_error",
    ],
)
async def test_registered_handlers__route_raises_error__responds_with_json_detail(
    error_app: FastAPI,
    error_client: AsyncClient,
    error: Exception,
    expected_status: int,
    expected_detail: str,
) -> None:
    error_app.state.error = error

    response = await error_client.get("/raise")

    assert response.status_code == expected_status
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"detail": expected_detail}
