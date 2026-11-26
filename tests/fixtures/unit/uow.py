from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.uow import UnitOfWork
from tests.fakes.savepoint import FakeSavepoint


@pytest.fixture
def savepoints() -> list[FakeSavepoint]:
    return []


@pytest.fixture
def uow_session(savepoints: list[FakeSavepoint]) -> AsyncMock:
    async def begin_nested() -> FakeSavepoint:
        savepoint = FakeSavepoint()
        savepoints.append(savepoint)
        return savepoint

    mock = AsyncMock(spec=AsyncSession)
    mock.begin_nested.side_effect = begin_nested
    return mock


@pytest.fixture
def uow(uow_session: AsyncMock) -> UnitOfWork:
    return UnitOfWork(uow_session)
