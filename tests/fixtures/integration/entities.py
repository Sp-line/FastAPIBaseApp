import itertools
from typing import TYPE_CHECKING

import pytest
import pytest_asyncio

from tests.constants import SEED_EMAIL
from tests.factories.account import AccountFactory
from tests.factories.booking import BookingFactory
from tests.factories.invoice import InvoiceFactory
from tests.factories.membership import MembershipFactory
from tests.fakes.models import Account

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.fakes.models import Booking
    from tests.fakes.models import Invoice
    from tests.fakes.models import Membership
    from tests.typedefs import MakeAccount


@pytest_asyncio.fixture
async def account(db_session: AsyncSession) -> Account:
    entity = AccountFactory.build()
    db_session.add(entity)
    await db_session.flush()
    return entity


@pytest.fixture
def make_account(db_session: AsyncSession) -> MakeAccount:
    sequence = itertools.count(1)

    async def make(
        email: str | None = None,
        balance: int = 0,
        nickname: str | None = None,
    ) -> Account:
        entity = Account(
            email=email or f"user{next(sequence)}@example.com",
            balance=balance,
            nickname=nickname,
        )
        db_session.add(entity)
        await db_session.flush()
        return entity

    return make


@pytest_asyncio.fixture
async def committed_account(
    db_session: AsyncSession,
    make_account: MakeAccount,
) -> Account:
    entity = await make_account(email=SEED_EMAIL)
    await db_session.commit()
    return entity


@pytest_asyncio.fixture
async def membership(db_session: AsyncSession, account: Account) -> Membership:
    entity = MembershipFactory.build(account_id=account.id)
    db_session.add(entity)
    await db_session.flush()
    return entity


@pytest_asyncio.fixture
async def invoice(db_session: AsyncSession, account: Account) -> Invoice:
    entity = InvoiceFactory.build(account_id=account.id)
    db_session.add(entity)
    await db_session.flush()
    return entity


@pytest_asyncio.fixture
async def booking(db_session: AsyncSession) -> Booking:
    entity = BookingFactory.build()
    db_session.add(entity)
    await db_session.flush()
    return entity
