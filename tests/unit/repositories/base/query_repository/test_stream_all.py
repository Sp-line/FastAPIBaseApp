from typing import TYPE_CHECKING
from typing import Any
from typing import cast

import pytest

from tests.fakes.stream import FakeStream

if TYPE_CHECKING:
    from unittest.mock import AsyncMock

    from tests.typedefs import WidgetQueryRepository
from tests.factories.widget import build_widgets


async def test_stream_all__batch_size_given__sets_yield_per_option(
    query_repository: WidgetQueryRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.stream_scalars.return_value = FakeStream([])

    _ = [item async for item in query_repository.stream_all(batch_size=250)]

    statement = mocked_session.stream_scalars.await_args.args[0]
    assert statement.get_execution_options()["yield_per"] == 250


async def test_stream_all__stream_exhausted__closes_stream(
    query_repository: WidgetQueryRepository,
    mocked_session: AsyncMock,
) -> None:
    stream = FakeStream(build_widgets(1, 2))
    mocked_session.stream_scalars.return_value = stream

    _ = [item async for item in query_repository.stream_all()]

    stream.close.assert_awaited_once()


async def test_stream_all__consumer_stops_early__closes_stream(
    query_repository: WidgetQueryRepository,
    mocked_session: AsyncMock,
) -> None:
    stream = FakeStream(build_widgets(1, 2, 3))
    mocked_session.stream_scalars.return_value = stream
    generator = cast("Any", query_repository.stream_all())

    _ = await anext(generator)
    await generator.aclose()

    stream.close.assert_awaited_once()


async def test_stream_all__iteration_fails__closes_stream_and_propagates_error(
    query_repository: WidgetQueryRepository,
    mocked_session: AsyncMock,
) -> None:
    stream = FakeStream(build_widgets(1, 2), fail_after=1)
    mocked_session.stream_scalars.return_value = stream

    with pytest.raises(RuntimeError, match="stream broke"):
        _ = [item async for item in query_repository.stream_all()]

    stream.close.assert_awaited_once()
