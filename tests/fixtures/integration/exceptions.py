from typing import TYPE_CHECKING
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi import Request
from httpx import ASGITransport
from httpx import AsyncClient
from sqlalchemy.dialects.postgresql import Range

from app.exceptions.handlers import register_exception_handlers
from tests.fakes.models import Account
from tests.fakes.models import Booking
from tests.fakes.models import Membership

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.fakes.repositories import FakeEntityRepository


@pytest.fixture
def error_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/raise")
    async def raise_error(request: Request) -> None:
        raise request.app.state.error

    return app


@pytest.fixture
async def error_client(error_app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=error_app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def entity_app(
    error_app: FastAPI,
    db_session: AsyncSession,
    entity_repository: FakeEntityRepository,
) -> FastAPI:
    @error_app.post("/accounts")
    async def create_account(payload: dict[str, Any]) -> dict[str, int]:
        account = Account(**payload)
        await entity_repository.add(account)
        return {"id": account.id}

    @error_app.delete("/accounts/{account_id}")
    async def delete_account(account_id: int) -> None:
        account = await db_session.get_one(Account, account_id)
        await entity_repository.delete(account)

    @error_app.post("/memberships")
    async def create_membership(payload: dict[str, Any]) -> dict[str, int]:
        membership = Membership(**payload)
        await entity_repository.add(membership)
        return {"id": membership.id}

    @error_app.post("/bookings")
    async def create_booking(payload: dict[str, int]) -> dict[str, int]:
        booking = Booking(period=Range(payload["lower"], payload["upper"]))
        await entity_repository.add(booking)
        return {"id": booking.id}

    return error_app
