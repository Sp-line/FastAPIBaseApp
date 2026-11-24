from typing import TYPE_CHECKING

import pytest_asyncio

from tests.factories.constrained import AccountFactory
from tests.factories.constrained import BookingFactory
from tests.factories.constrained import InvoiceFactory
from tests.factories.constrained import MembershipFactory

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.fakes.models import Account
    from tests.fakes.models import Booking
    from tests.fakes.models import Invoice
    from tests.fakes.models import Membership


@pytest_asyncio.fixture
async def account(db_session: AsyncSession) -> Account:
    entity = AccountFactory.build()
    db_session.add(entity)
    await db_session.flush()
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
