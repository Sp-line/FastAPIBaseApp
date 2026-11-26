from typing import TYPE_CHECKING

import pytest

from tests.fakes.models import Account
from tests.fakes.schemas import AccountCreate
from tests.utils.sql import compile_sql

if TYPE_CHECKING:
    from unittest.mock import AsyncMock

    from tests.typedefs import AccountRepository
from tests.fakes.results import fake_result


async def test_upsert__no_update_fields__updates_every_non_conflict_field(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.execute.return_value = fake_result(one=Account(id=1, email="a@x"))

    await command_repository.upsert(
        AccountCreate(email="a@x"), conflict_fields=("email",)
    )

    sql = compile_sql(mocked_session.execute.await_args.args[0])
    assert "ON CONFLICT (email) DO UPDATE SET balance = excluded.balance, " in sql.text
    assert "nickname = excluded.nickname" in sql.text
    assert "email = excluded.email" not in sql.text


async def test_upsert__explicit_update_fields__updates_only_those_fields(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.execute.return_value = fake_result(one=Account(id=1, email="a@x"))

    await command_repository.upsert(
        AccountCreate(email="a@x"),
        conflict_fields=("email",),
        update_fields=("balance",),
    )

    sql = compile_sql(mocked_session.execute.await_args.args[0])
    assert "DO UPDATE SET balance = excluded.balance RETURNING" in sql.text
    assert "nickname = excluded.nickname" not in sql.text


async def test_upsert__any_call__refreshes_instances_from_returned_row(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.execute.return_value = fake_result(one=Account(id=1, email="a@x"))

    await command_repository.upsert(
        AccountCreate(email="a@x"), conflict_fields=("email",)
    )

    statement = mocked_session.execute.await_args.args[0]
    assert statement.get_execution_options()["populate_existing"] is True


@pytest.mark.parametrize(
    "empty",
    [[], (), iter([])],
    ids=["list", "tuple", "iterator"],
)
async def test_bulk_upsert__empty_input__returns_empty_without_query(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
    empty: object,
) -> None:
    result = await command_repository.bulk_upsert(
        empty,  # type: ignore[arg-type]
        conflict_fields=("email",),
    )

    assert result == []
    mocked_session.scalars.assert_not_awaited()


async def test_bulk_upsert__several_items__upserts_all_rows_in_one_statement(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    rows = (Account(id=1, email="a@x"), Account(id=2, email="b@x"))
    mocked_session.scalars.return_value = fake_result(many=rows)

    result = await command_repository.bulk_upsert(
        [AccountCreate(email="a@x"), AccountCreate(email="b@x")],
        conflict_fields=("email",),
        update_fields=("balance", "nickname"),
    )

    sql = compile_sql(mocked_session.scalars.await_args.args[0])
    assert result == list(rows)
    mocked_session.scalars.assert_awaited_once()
    assert sql.text.count("(%(email_m0)s") == 1
    assert "ON CONFLICT (email) DO UPDATE SET balance = excluded.balance," in sql.text
