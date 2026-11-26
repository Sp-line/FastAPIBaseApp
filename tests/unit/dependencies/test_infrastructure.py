from typing import TYPE_CHECKING

from dishka import make_async_container

from app.core.config import settings
from app.core.models.db import Database
from app.dependencies.infrastructure import InfrastructureProvider
from app.repositories.uow import UnitOfWork

if TYPE_CHECKING:
    from unittest.mock import AsyncMock
    from unittest.mock import MagicMock

    from dishka import AsyncContainer


async def test_get_database__resolved__builds_database_from_settings(
    database_class: MagicMock,
    database_instance: MagicMock,
) -> None:
    container = make_async_container(InfrastructureProvider())

    database = await container.get(Database)
    await container.close()

    assert database is database_instance
    database_class.assert_called_once_with(
        url=str(settings.db.url),
        echo=settings.db.echo,
        echo_pool=settings.db.echo_pool,
        pool_size=settings.db.pool_size,
        max_overflow=settings.db.max_overflow,
    )


async def test_get_database__container_closed__disposes_database_once(
    database_class: MagicMock,  # noqa: ARG001
    database_instance: MagicMock,
) -> None:
    container = make_async_container(InfrastructureProvider())
    await container.get(Database)

    await container.close()

    database_instance.dispose.assert_awaited_once()


async def test_get_database__container_closed_with_error__still_disposes_database(
    database_class: MagicMock,  # noqa: ARG001
    database_instance: MagicMock,
) -> None:
    container = make_async_container(InfrastructureProvider())
    await container.get(Database)

    await container.close(exception=RuntimeError("shutdown failed"))

    database_instance.dispose.assert_awaited_once()


async def test_get_database__not_requested__is_not_created(
    database_class: MagicMock,
) -> None:
    container = make_async_container(InfrastructureProvider())

    await container.close()

    database_class.assert_not_called()


async def test_uow__resolved_in_request_scope__is_bound_to_request_session(
    mocked_session_container: AsyncContainer,
    mocked_session: AsyncMock,
) -> None:
    async with mocked_session_container() as request_container:
        uow = await request_container.get(UnitOfWork)

        async with uow:
            pass

    mocked_session.commit.assert_awaited_once()


async def test_uow__resolved_twice_in_one_request__returns_same_instance(
    mocked_session_container: AsyncContainer,
) -> None:
    async with mocked_session_container() as request_container:
        first = await request_container.get(UnitOfWork)
        second = await request_container.get(UnitOfWork)

    assert first is second


async def test_uow__resolved_in_different_requests__returns_distinct_instances(
    mocked_session_container: AsyncContainer,
) -> None:
    async with mocked_session_container() as first_request:
        first = await first_request.get(UnitOfWork)
    async with mocked_session_container() as second_request:
        second = await second_request.get(UnitOfWork)

    assert first is not second
