from typing import TYPE_CHECKING

import pytest

from tests.utils.sql import compile_sql

if TYPE_CHECKING:
    from unittest.mock import AsyncMock

    from tests.typedefs import AccountRepository
from tests.fakes.results import fake_result


async def test_delete__existing_id__deletes_by_id_and_returns_it(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.execute.return_value = fake_result(one_or_none=7)

    result = await command_repository.delete(7)

    sql = compile_sql(mocked_session.execute.await_args.args[0])
    assert result == 7
    assert sql.text.startswith("DELETE FROM accounts WHERE")
    assert "RETURNING accounts.id" in sql.text
    assert 7 in sql.params.values()


async def test_delete__row_missing__returns_none(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.execute.return_value = fake_result(one_or_none=None)

    result = await command_repository.delete(404)

    assert result is None


@pytest.mark.parametrize(
    "empty",
    [[], (), iter([])],
    ids=["list", "tuple", "iterator"],
)
async def test_bulk_delete__empty_input__returns_empty_without_query(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
    empty: object,
) -> None:
    result = await command_repository.bulk_delete(empty)  # type: ignore[arg-type]

    assert result == []
    mocked_session.scalars.assert_not_awaited()


async def test_bulk_delete__duplicate_ids__deletes_each_id_once(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.scalars.return_value = fake_result(many=(1, 2))

    result = await command_repository.bulk_delete([2, 1, 2, 1])

    sql = compile_sql(mocked_session.scalars.await_args.args[0])
    assert result == [1, 2]
    assert sorted(next(iter(sql.params.values()))) == [1, 2]  # type: ignore[call-overload]
