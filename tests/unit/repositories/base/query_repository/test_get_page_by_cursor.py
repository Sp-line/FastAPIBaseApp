from typing import TYPE_CHECKING
from unittest.mock import AsyncMock
from unittest.mock import MagicMock

if TYPE_CHECKING:
    from tests.typedefs import WidgetQueryRepository


async def test_get_page_by_cursor__zero_cursor__still_applies_filter(
    query_repository: WidgetQueryRepository,
    mocked_session: AsyncMock,
) -> None:
    result = MagicMock()
    result.all.return_value = []
    mocked_session.scalars.return_value = result

    await query_repository.get_page_by_cursor(cursor=0, limit=10)

    statement = mocked_session.scalars.await_args.args[0]
    assert statement.whereclause is not None
