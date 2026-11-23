from typing import TYPE_CHECKING
from typing import Any
from typing import cast
from unittest.mock import AsyncMock
from unittest.mock import MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.base import QueryRepository
from tests.factories.widget import WidgetFactory
from tests.fakes.models import Widget
from tests.fakes.stream import FakeStream

if TYPE_CHECKING:
    from collections.abc import Iterable


def widgets(*ids: int) -> list[Widget]:
    return [WidgetFactory.build(id=obj_id) for obj_id in ids]


@pytest.fixture
def session() -> AsyncMock:
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def repository(session: AsyncMock) -> QueryRepository[Widget]:
    return QueryRepository(Widget, session)


@pytest.mark.parametrize("for_update", [False, True])
async def test_get_by_id__for_update_given__forwards_lock_option(
    repository: QueryRepository[Widget],
    session: AsyncMock,
    *,
    for_update: bool,
) -> None:
    await repository.get_by_id(7, for_update=for_update)

    session.get.assert_awaited_once_with(Widget, 7, with_for_update=for_update)


@pytest.mark.parametrize(
    "obj_ids",
    [[], (), set(), iter([])],
    ids=["list", "tuple", "set", "iterator"],
)
async def test_get_by_ids__empty_iterable__returns_empty_without_query(
    repository: QueryRepository[Widget],
    session: AsyncMock,
    obj_ids: Iterable[int],
) -> None:
    result = await repository.get_by_ids(obj_ids)

    assert result == []
    session.scalars.assert_not_awaited()


async def test_stream_all__batch_size_given__sets_yield_per_option(
    repository: QueryRepository[Widget],
    session: AsyncMock,
) -> None:
    session.stream_scalars.return_value = FakeStream([])

    _ = [item async for item in repository.stream_all(batch_size=250)]

    statement = session.stream_scalars.await_args.args[0]
    assert statement.get_execution_options()["yield_per"] == 250


async def test_stream_all__stream_exhausted__closes_stream(
    repository: QueryRepository[Widget],
    session: AsyncMock,
) -> None:
    stream = FakeStream(widgets(1, 2))
    session.stream_scalars.return_value = stream

    _ = [item async for item in repository.stream_all()]

    stream.close.assert_awaited_once()


async def test_stream_all__consumer_stops_early__closes_stream(
    repository: QueryRepository[Widget],
    session: AsyncMock,
) -> None:
    stream = FakeStream(widgets(1, 2, 3))
    session.stream_scalars.return_value = stream
    generator = cast("Any", repository.stream_all())

    _ = await anext(generator)
    await generator.aclose()

    stream.close.assert_awaited_once()


async def test_stream_all__iteration_fails__closes_stream_and_propagates_error(
    repository: QueryRepository[Widget],
    session: AsyncMock,
) -> None:
    stream = FakeStream(widgets(1, 2), fail_after=1)
    session.stream_scalars.return_value = stream

    with pytest.raises(RuntimeError, match="stream broke"):
        _ = [item async for item in repository.stream_all()]

    stream.close.assert_awaited_once()


async def test_get_page_by_cursor__zero_cursor__still_applies_filter(
    repository: QueryRepository[Widget],
    session: AsyncMock,
) -> None:
    result = MagicMock()
    result.all.return_value = []
    session.scalars.return_value = result

    await repository.get_page_by_cursor(cursor=0, limit=10)

    statement = session.scalars.await_args.args[0]
    assert statement.whereclause is not None
