from typing import TYPE_CHECKING

import pytest

from app.repositories.uow import UnitOfWork

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
def db_uow(db_session: AsyncSession) -> UnitOfWork:
    return UnitOfWork(db_session)
