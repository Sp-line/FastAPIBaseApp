from typing import TYPE_CHECKING
from typing import Any

import pytest
from fastapi import status
from sqlalchemy.dialects.postgresql import Range

from app.constants.messages.db import DBErrorMessage
from tests.factories.constrained import BOOKING_LOWER
from tests.factories.constrained import BOOKING_UPPER
from tests.fakes.models import Account
from tests.fakes.models import Booking
from tests.fakes.models import Membership
from tests.fakes.repositories import FakeEntityRepository

if TYPE_CHECKING:
    from fastapi import FastAPI
    from httpx import AsyncClient
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.postgres


@pytest.fixture
def entity_app(error_app: FastAPI, db_session: AsyncSession) -> FastAPI:
    repository = FakeEntityRepository(db_session)

    @error_app.post("/accounts")
    async def create_account(payload: dict[str, Any]) -> dict[str, int]:
        account = Account(**payload)
        await repository.add(account)
        return {"id": account.id}

    @error_app.delete("/accounts/{account_id}")
    async def delete_account(account_id: int) -> None:
        account = await db_session.get_one(Account, account_id)
        await repository.delete(account)

    @error_app.post("/memberships")
    async def create_membership(payload: dict[str, Any]) -> dict[str, int]:
        membership = Membership(**payload)
        await repository.add(membership)
        return {"id": membership.id}

    @error_app.post("/bookings")
    async def create_booking(payload: dict[str, int]) -> dict[str, int]:
        booking = Booking(period=Range(payload["lower"], payload["upper"]))
        await repository.add(booking)
        return {"id": booking.id}

    return error_app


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


@pytest.mark.usefixtures("entity_app", "invoice")
async def test_delete_accounts__account_referenced_by_invoice__responds_409(
    error_client: AsyncClient,
    account: Account,
) -> None:
    response = await error_client.delete(f"/accounts/{account.id}")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": DBErrorMessage.DELETE_CONSTRAINT}
