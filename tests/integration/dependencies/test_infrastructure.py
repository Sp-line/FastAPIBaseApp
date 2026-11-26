from typing import TYPE_CHECKING

import pytest
from dishka import Scope

from app.repositories.base import QueryRepository
from app.repositories.uow import UnitOfWork
from tests.fakes.models import Account

if TYPE_CHECKING:
    from dishka import AsyncContainer
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.typedefs import MakeAccount
from tests.fakes.errors import BoomError

pytestmark = pytest.mark.postgres


async def test_uow__block_succeeds__persists_rows_through_resolved_session(
    dishka_container: AsyncContainer,
    db_session: AsyncSession,
) -> None:
    async with dishka_container(scope=Scope.REQUEST) as request:
        uow = await request.get(UnitOfWork)
        async with uow:
            db_session.add(Account(email="di@example.com", balance=0))

    db_session.expire_all()
    stored = await QueryRepository(Account, db_session).get_all()
    assert [row.email for row in stored] == ["di@example.com"]


async def test_uow__block_raises__rolls_back_rows_through_resolved_session(
    dishka_container: AsyncContainer,
    db_session: AsyncSession,
    make_account: MakeAccount,
) -> None:
    await make_account(email="seed@example.com")
    await db_session.commit()

    async def add_then_fail() -> None:
        async with dishka_container(scope=Scope.REQUEST) as request:
            uow = await request.get(UnitOfWork)
            async with uow:
                db_session.add(Account(email="lost@example.com", balance=0))
                await db_session.flush()
                raise BoomError

    with pytest.raises(BoomError):
        await add_then_fail()

    stored = await QueryRepository(Account, db_session).get_all()
    assert [row.email for row in stored] == ["seed@example.com"]
