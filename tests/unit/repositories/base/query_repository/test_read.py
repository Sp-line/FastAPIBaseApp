from typing import TYPE_CHECKING

import pytest

from tests.fakes.models import Widget

if TYPE_CHECKING:
    from collections.abc import Iterable
    from unittest.mock import AsyncMock

    from tests.typedefs import WidgetQueryRepository


@pytest.mark.parametrize("for_update", [False, True])
async def test_get_by_id__for_update_given__forwards_lock_option(
    query_repository: WidgetQueryRepository,
    mocked_session: AsyncMock,
    *,
    for_update: bool,
) -> None:
    await query_repository.get_by_id(7, for_update=for_update)

    mocked_session.get.assert_awaited_once_with(Widget, 7, with_for_update=for_update)


@pytest.mark.parametrize(
    "obj_ids",
    [[], (), set(), iter([])],
    ids=["list", "tuple", "set", "iterator"],
)
async def test_get_by_ids__empty_iterable__returns_empty_without_query(
    query_repository: WidgetQueryRepository,
    mocked_session: AsyncMock,
    obj_ids: Iterable[int],
) -> None:
    result = await query_repository.get_by_ids(obj_ids)

    assert result == []
    mocked_session.scalars.assert_not_awaited()
