from contextlib import aclosing
from typing import TYPE_CHECKING
from typing import cast

import pytest

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.fakes.models import Widget
    from tests.typedefs import WidgetQueryRepository
from tests.helpers.db import seed_widgets
from tests.utils.models import ids_of

pytestmark = pytest.mark.postgres


async def test_stream_all__rows_exist__yields_rows_in_id_order(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 5, 1, 3, 2, 4)

    result = [item async for item in widget_repository.stream_all(batch_size=2)]

    assert ids_of(result) == [1, 2, 3, 4, 5]


async def test_stream_all__empty_table__yields_nothing(
    widget_repository: WidgetQueryRepository,
) -> None:
    result = [item async for item in widget_repository.stream_all()]

    assert result == []


async def test_stream_all__consumer_breaks_early__session_remains_usable(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2, 3)

    first_id: int | None = None
    stream_generator = cast(
        "AsyncGenerator[Widget]",
        widget_repository.stream_all(batch_size=2),
    )
    async with aclosing(stream_generator) as stream:
        async for item in stream:
            first_id = item.id
            break

    result = await widget_repository.get_by_id(3)

    assert first_id == 1
    assert result is not None
    assert result.id == 3
