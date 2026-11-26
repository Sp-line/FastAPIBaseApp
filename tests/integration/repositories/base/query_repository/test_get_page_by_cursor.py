from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.typedefs import WidgetQueryRepository
from tests.helpers.db import seed_widgets
from tests.utils.models import ids_of

pytestmark = pytest.mark.postgres


async def test_get_page_by_cursor__first_page__returns_limit_and_cursor(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, *range(1, 8))

    page = await widget_repository.get_page_by_cursor(limit=3)

    assert ids_of(page.items) == [1, 2, 3]
    assert page.next_cursor == 3


async def test_get_page_by_cursor__cursor_given__starts_strictly_after_it(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, *range(1, 8))

    page = await widget_repository.get_page_by_cursor(cursor=3, limit=3)

    assert ids_of(page.items) == [4, 5, 6]
    assert page.next_cursor == 6


async def test_get_page_by_cursor__last_partial_page__has_no_next_cursor(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, *range(1, 8))

    page = await widget_repository.get_page_by_cursor(cursor=6, limit=3)

    assert ids_of(page.items) == [7]
    assert page.next_cursor is None


async def test_get_page_by_cursor__exact_page__has_no_next_cursor(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2, 3)

    page = await widget_repository.get_page_by_cursor(limit=3)

    assert ids_of(page.items) == [1, 2, 3]
    assert page.next_cursor is None


async def test_get_page_by_cursor__cursor_past_last_row__returns_empty_page(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2)

    page = await widget_repository.get_page_by_cursor(cursor=2, limit=5)

    assert page.items == []
    assert page.next_cursor is None


async def test_get_page_by_cursor__gapped_ids__uses_actual_next_cursor(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 10, 20, 30, 40)

    page = await widget_repository.get_page_by_cursor(cursor=15, limit=2)

    assert ids_of(page.items) == [20, 30]
    assert page.next_cursor == 30


async def test_get_page_by_cursor__following_cursors__visits_each_row_once(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, *range(1, 11))
    collected: list[int] = []
    cursor: int | None = None

    while True:
        page = await widget_repository.get_page_by_cursor(cursor=cursor, limit=3)
        collected.extend(ids_of(page.items))
        cursor = page.next_cursor
        if cursor is None:
            break

    assert collected == list(range(1, 11))


async def test_get_page_by_cursor__zero_limit__returns_empty_page_without_cursor(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2)

    page = await widget_repository.get_page_by_cursor(limit=0)

    assert page.items == []
    assert page.next_cursor is None
