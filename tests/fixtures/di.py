from __future__ import annotations

from typing import TYPE_CHECKING

import pytest_asyncio
from dishka import AsyncContainer
from dishka import Scope
from dishka import make_async_container
from dishka import provide

from app.dependencies.infrastructure import InfrastructureProvider

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from sqlalchemy.ext.asyncio import AsyncSession


@pytest_asyncio.fixture(scope="function", loop_scope="session")
async def test_infrastructure_provider(
    db_session: AsyncSession,
) -> InfrastructureProvider:
    class TestInfrastructureProvider(InfrastructureProvider):
        @provide(scope=Scope.REQUEST)
        def get_db_session(self) -> AsyncSession:
            return db_session

    return TestInfrastructureProvider()


@pytest_asyncio.fixture(scope="function", loop_scope="session")
async def dishka_container(
    test_infrastructure_provider: InfrastructureProvider,
) -> AsyncIterator[AsyncContainer]:
    container = make_async_container(
        test_infrastructure_provider,
    )

    yield container

    await container.close()
