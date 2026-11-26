from typing import TYPE_CHECKING

import pytest

from tests.fakes.models import Account
from tests.fakes.schemas import AccountCreate
from tests.utils.sql import compile_sql

if TYPE_CHECKING:
    from unittest.mock import AsyncMock

    from tests.typedefs import AccountRepository
from tests.fakes.results import fake_result


async def test_create__valid_data__inserts_dumped_values_and_returns_row(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    account = Account(id=1, email="a@x")
    mocked_session.execute.return_value = fake_result(one=account)

    result = await command_repository.create(AccountCreate(email="a@x", balance=5))

    sql = compile_sql(mocked_session.execute.await_args.args[0])
    assert result is account
    assert sql.text.startswith("INSERT INTO accounts")
    assert "RETURNING" in sql.text
    assert sql.params == {"email": "a@x", "balance": 5, "nickname": None}


@pytest.mark.parametrize(
    "empty",
    [[], (), iter([])],
    ids=["list", "tuple", "iterator"],
)
async def test_bulk_create__empty_input__returns_empty_without_query(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
    empty: object,
) -> None:
    result = await command_repository.bulk_create(empty)  # type: ignore[arg-type]

    assert result == []
    mocked_session.scalars.assert_not_awaited()


async def test_bulk_create__several_items__passes_dumped_rows_as_parameters(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    rows = (Account(id=1, email="a@x"), Account(id=2, email="b@x"))
    mocked_session.scalars.return_value = fake_result(many=rows)

    result = await command_repository.bulk_create(
        [AccountCreate(email="a@x"), AccountCreate(email="b@x", balance=2)],
    )

    assert result == list(rows)
    assert mocked_session.scalars.await_args.args[1] == [
        {"email": "a@x", "balance": 0, "nickname": None},
        {"email": "b@x", "balance": 2, "nickname": None},
    ]
