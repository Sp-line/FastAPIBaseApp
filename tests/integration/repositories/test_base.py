from contextlib import aclosing
from typing import TYPE_CHECKING
from typing import cast

import pytest

from app.repositories.base import QueryRepository
from tests.factories.widget import WidgetFactory
from tests.fakes.models import Widget

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from collections.abc import Iterable

    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.postgres


@pytest.fixture
def repository(db_session: AsyncSession) -> QueryRepository[Widget]:
    return QueryRepository(Widget, db_session)


async def seed(session: AsyncSession, *obj_ids: int) -> None:
    session.add_all([WidgetFactory.build(id=obj_id) for obj_id in obj_ids])
    await session.flush()
    session.expunge_all()


def ids(widgets: Iterable[Widget]) -> list[int]:
    return [widget.id for widget in widgets]


async def test_get_by_id__existing_id__returns_matching_row(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2, 3)

    result = await repository.get_by_id(2)

    assert result is not None
    assert result.id == 2


async def test_get_by_id__missing_id__returns_none(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1)

    result = await repository.get_by_id(999)

    assert result is None


@pytest.mark.parametrize(
    ("obj_id", "expected"),
    [(2, True), (999, False)],
    ids=["existing_id", "missing_id"],
)
async def test_exists__id_lookup__returns_presence(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
    *,
    obj_id: int,
    expected: bool,
) -> None:
    await seed(db_session, 1, 2, 3)

    result = await repository.exists(obj_id)

    assert result is expected


async def test_count__rows_exist__returns_row_count(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2, 3)

    result = await repository.count()

    assert result == 3


async def test_count__table_empty__returns_zero(
    repository: QueryRepository[Widget],
) -> None:
    result = await repository.count()

    assert result == 0


async def test_get_all__unordered_rows__returns_rows_sorted_by_id(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 5, 1, 3, 2, 4)

    result = await repository.get_all()

    assert ids(result) == [1, 2, 3, 4, 5]


async def test_get_all__skip_and_limit__returns_requested_window(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, *range(1, 11))

    result = await repository.get_all(skip=3, limit=4)

    assert ids(result) == [4, 5, 6, 7]


async def test_get_all__skip_beyond_rows__returns_empty_sequence(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2)

    result = await repository.get_all(skip=10)

    assert result == []


async def test_get_all__empty_table__returns_empty_sequence(
    repository: QueryRepository[Widget],
) -> None:
    result = await repository.get_all()

    assert result == []


async def test_get_all__limit_zero__returns_empty_sequence(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2)

    result = await repository.get_all(limit=0)

    assert result == []


async def test_get_by_ids__duplicates_and_unknown_ids__returns_unique_matches_sorted(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2, 3)

    result = await repository.get_by_ids([3, 3, 99, 1, 2, 1])

    assert ids(result) == [1, 2, 3]


async def test_get_by_ids__generator_input__returns_unique_matches_sorted(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2, 3)

    result = await repository.get_by_ids(obj_id for obj_id in (3, 1, 3))

    assert ids(result) == [1, 3]


async def test_get_by_ids__empty_input__returns_empty_sequence(
    repository: QueryRepository[Widget],
) -> None:
    result = await repository.get_by_ids([])

    assert result == []


async def test_get_by_ids__only_unknown_ids__returns_empty_sequence(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2, 3)

    result = await repository.get_by_ids([99, 100])

    assert result == []


async def test_stream_all__rows_exist__yields_rows_in_id_order(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 5, 1, 3, 2, 4)

    result = [item async for item in repository.stream_all(batch_size=2)]

    assert ids(result) == [1, 2, 3, 4, 5]


async def test_stream_all__empty_table__yields_nothing(
    repository: QueryRepository[Widget],
) -> None:
    result = [item async for item in repository.stream_all()]

    assert result == []


async def test_stream_all__consumer_breaks_early__session_remains_usable(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2, 3)

    first_id: int | None = None
    stream_generator = cast(
        "AsyncGenerator[Widget]",
        repository.stream_all(batch_size=2),
    )
    async with aclosing(stream_generator) as stream:
        async for item in stream:
            first_id = item.id
            break

    result = await repository.get_by_id(3)

    assert first_id == 1
    assert result is not None
    assert result.id == 3


async def test_get_page_by_cursor__first_page__returns_limit_and_cursor(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, *range(1, 8))

    page = await repository.get_page_by_cursor(limit=3)

    assert ids(page.items) == [1, 2, 3]
    assert page.next_cursor == 3


async def test_get_page_by_cursor__cursor_given__starts_strictly_after_it(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, *range(1, 8))

    page = await repository.get_page_by_cursor(cursor=3, limit=3)

    assert ids(page.items) == [4, 5, 6]
    assert page.next_cursor == 6


async def test_get_page_by_cursor__last_partial_page__has_no_next_cursor(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, *range(1, 8))

    page = await repository.get_page_by_cursor(cursor=6, limit=3)

    assert ids(page.items) == [7]
    assert page.next_cursor is None


async def test_get_page_by_cursor__exact_page__has_no_next_cursor(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2, 3)

    page = await repository.get_page_by_cursor(limit=3)

    assert ids(page.items) == [1, 2, 3]
    assert page.next_cursor is None


async def test_get_page_by_cursor__cursor_past_last_row__returns_empty_page(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2)

    page = await repository.get_page_by_cursor(cursor=2, limit=5)

    assert page.items == []
    assert page.next_cursor is None


async def test_get_page_by_cursor__gapped_ids__uses_actual_next_cursor(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 10, 20, 30, 40)

    page = await repository.get_page_by_cursor(cursor=15, limit=2)

    assert ids(page.items) == [20, 30]
    assert page.next_cursor == 30


async def test_get_page_by_cursor__following_cursors__visits_each_row_once(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, *range(1, 11))
    collected: list[int] = []
    cursor: int | None = None

    while True:
        page = await repository.get_page_by_cursor(cursor=cursor, limit=3)
        collected.extend(ids(page.items))
        cursor = page.next_cursor
        if cursor is None:
            break

    assert collected == list(range(1, 11))


async def test_get_page_by_cursor__zero_limit__returns_empty_page_without_cursor(
    repository: QueryRepository[Widget],
    db_session: AsyncSession,
) -> None:
    await seed(db_session, 1, 2)

    page = await repository.get_page_by_cursor(limit=0)

    assert page.items == []
    assert page.next_cursor is None
