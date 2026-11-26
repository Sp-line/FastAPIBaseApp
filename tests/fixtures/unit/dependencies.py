from typing import TYPE_CHECKING
from unittest.mock import AsyncMock
from unittest.mock import MagicMock

import pytest
import pytest_asyncio
from dishka import Scope
from dishka import make_async_container
from dishka import provide
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: TC002

from app.core.models.db import Database
from app.dependencies import infrastructure
from app.dependencies.infrastructure import InfrastructureProvider

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from dishka import AsyncContainer


@pytest.fixture
def database_instance() -> MagicMock:
    instance = MagicMock(spec=Database)
    instance.dispose = AsyncMock()
    return instance


@pytest.fixture
def database_class(
    monkeypatch: pytest.MonkeyPatch,
    database_instance: MagicMock,
) -> MagicMock:
    database_class = MagicMock(return_value=database_instance)
    monkeypatch.setattr(infrastructure, "Database", database_class)
    return database_class


@pytest_asyncio.fixture
async def mocked_session_container(
    mocked_session: AsyncMock,
) -> AsyncIterator[AsyncContainer]:
    class MockedSessionProvider(InfrastructureProvider):
        @provide(scope=Scope.REQUEST)
        def get_db_session(self) -> AsyncSession:
            return mocked_session

    container = make_async_container(MockedSessionProvider())

    yield container

    await container.close()
