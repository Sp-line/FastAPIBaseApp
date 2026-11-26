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
from tests.constants import BOOKING_LOWER
from tests.constants import BOOKING_UPPER
from tests.factories.integrity_error import build_integrity_error

if TYPE_CHECKING:
    from fastapi import FastAPI
    from httpx import AsyncClient

    from tests.fakes.models import Account
    from tests.fakes.models import Membership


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


@pytest.mark.postgres
@pytest.mark.usefixtures("entity_app")
async def test_post_accounts__valid_payload__creates_account(
    error_client: AsyncClient,
) -> None:
    response = await error_client.post(
        "/accounts",
        json={"email": "new@example.com", "balance": 5},
    )

    assert response.status_code == status.HTTP_200_OK
    assert isinstance(response.json()["id"], int)


@pytest.mark.postgres
@pytest.mark.usefixtures("entity_app")
async def test_post_accounts__duplicate_email__responds_409_naming_the_field(
    error_client: AsyncClient,
    account: Account,
) -> None:
    response = await error_client.post(
        "/accounts",
        json={"email": account.email, "balance": 0},
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": "Resource with this email already exists."}


@pytest.mark.postgres
@pytest.mark.usefixtures("entity_app")
async def test_post_accounts__negative_balance__responds_422_check_violation(
    error_client: AsyncClient,
) -> None:
    response = await error_client.post(
        "/accounts",
        json={"email": "neg@example.com", "balance": -1},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json() == {"detail": DBErrorMessage.CHECK_CONSTRAINT}


@pytest.mark.postgres
@pytest.mark.usefixtures("entity_app")
async def test_post_memberships__missing_account__responds_422_related_not_found(
    error_client: AsyncClient,
) -> None:
    response = await error_client.post(
        "/memberships",
        json={"account_id": 999_999, "team": "ghosts"},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json() == {
        "detail": "Related resource for field 'account_id' not found.",
    }


@pytest.mark.postgres
@pytest.mark.usefixtures("entity_app")
async def test_post_memberships__duplicate_pair__responds_409_listing_fields(
    error_client: AsyncClient,
    membership: Membership,
) -> None:
    response = await error_client.post(
        "/memberships",
        json={"account_id": membership.account_id, "team": membership.team},
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {
        "detail": "Resource with these fields already exists: account_id, team.",
    }


@pytest.mark.postgres
@pytest.mark.usefixtures("entity_app", "booking")
async def test_post_bookings__overlapping_period__responds_409_exclusion(
    error_client: AsyncClient,
) -> None:
    response = await error_client.post(
        "/bookings",
        json={"lower": BOOKING_LOWER + 1, "upper": BOOKING_UPPER + 5},
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": DBErrorMessage.EXCLUSION_CONSTRAINT}


@pytest.mark.postgres
@pytest.mark.usefixtures("entity_app", "invoice")
async def test_delete_accounts__account_referenced_by_invoice__responds_409(
    error_client: AsyncClient,
    account: Account,
) -> None:
    response = await error_client.delete(f"/accounts/{account.id}")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": DBErrorMessage.DELETE_CONSTRAINT}
