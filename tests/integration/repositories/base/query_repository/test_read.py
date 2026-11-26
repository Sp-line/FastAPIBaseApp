from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.typedefs import WidgetQueryRepository
from tests.helpers.db import seed_widgets
from tests.utils.models import ids_of

pytestmark = pytest.mark.postgres


async def test_get_by_id__existing_id__returns_matching_row(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2, 3)

    result = await widget_repository.get_by_id(2)

    assert result is not None
    assert result.id == 2


async def test_get_by_id__missing_id__returns_none(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1)

    result = await widget_repository.get_by_id(999)

    assert result is None


@pytest.mark.parametrize(
    ("obj_id", "expected"),
    [(2, True), (999, False)],
    ids=["existing_id", "missing_id"],
)
async def test_exists__id_lookup__returns_presence(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
    *,
    obj_id: int,
    expected: bool,
) -> None:
    await seed_widgets(db_session, 1, 2, 3)

    result = await widget_repository.exists(obj_id)

    assert result is expected


async def test_count__rows_exist__returns_row_count(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2, 3)

    result = await widget_repository.count()

    assert result == 3


async def test_count__table_empty__returns_zero(
    widget_repository: WidgetQueryRepository,
) -> None:
    result = await widget_repository.count()

    assert result == 0


async def test_get_all__unordered_rows__returns_rows_sorted_by_id(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 5, 1, 3, 2, 4)

    result = await widget_repository.get_all()

    assert ids_of(result) == [1, 2, 3, 4, 5]


async def test_get_all__skip_and_limit__returns_requested_window(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, *range(1, 11))

    result = await widget_repository.get_all(skip=3, limit=4)

    assert ids_of(result) == [4, 5, 6, 7]


async def test_get_all__skip_beyond_rows__returns_empty_sequence(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2)

    result = await widget_repository.get_all(skip=10)

    assert result == []


async def test_get_all__empty_table__returns_empty_sequence(
    widget_repository: WidgetQueryRepository,
) -> None:
    result = await widget_repository.get_all()

    assert result == []


async def test_get_all__limit_zero__returns_empty_sequence(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2)

    result = await widget_repository.get_all(limit=0)

    assert result == []


async def test_get_by_ids__duplicates_and_unknown_ids__returns_unique_matches_sorted(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2, 3)

    result = await widget_repository.get_by_ids([3, 3, 99, 1, 2, 1])

    assert ids_of(result) == [1, 2, 3]


async def test_get_by_ids__generator_input__returns_unique_matches_sorted(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2, 3)

    result = await widget_repository.get_by_ids(obj_id for obj_id in (3, 1, 3))

    assert ids_of(result) == [1, 3]


async def test_get_by_ids__empty_input__returns_empty_sequence(
    widget_repository: WidgetQueryRepository,
) -> None:
    result = await widget_repository.get_by_ids([])

    assert result == []


async def test_get_by_ids__only_unknown_ids__returns_empty_sequence(
    widget_repository: WidgetQueryRepository,
    db_session: AsyncSession,
) -> None:
    await seed_widgets(db_session, 1, 2, 3)

    result = await widget_repository.get_by_ids([99, 100])

    assert result == []
