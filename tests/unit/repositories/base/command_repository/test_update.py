from typing import TYPE_CHECKING

import pytest

from app.exceptions.db import UniqueFieldError
from tests.factories.integrity_error import build_integrity_error
from tests.fakes.models import Account
from tests.fakes.schemas import AccountUpdate
from tests.utils.sql import compile_sql

if TYPE_CHECKING:
    from unittest.mock import AsyncMock

    from tests.typedefs import AccountRepository
from tests.fakes.results import fake_result


async def test_update__no_fields_set__skips_update_and_returns_current_row(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    account = Account(id=7, email="a@x")
    mocked_session.get.return_value = account

    result = await command_repository.update(7, AccountUpdate())

    assert result is account
    mocked_session.get.assert_awaited_once_with(Account, 7)
    mocked_session.execute.assert_not_awaited()


async def test_update__fields_set__updates_only_set_fields_of_given_id(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    account = Account(id=7, email="a@x")
    mocked_session.execute.return_value = fake_result(one_or_none=account)

    result = await command_repository.update(7, AccountUpdate(balance=3))

    statement = mocked_session.execute.await_args.args[0]
    sql = compile_sql(statement)
    assert result is account
    assert sql.text.startswith("UPDATE accounts SET balance=")
    assert "email" not in sql.text.split("WHERE")[0]
    assert sql.params["balance"] == 3
    assert 7 in sql.params.values()
    assert statement.get_execution_options()["populate_existing"] is True


async def test_update__field_explicitly_set_to_none__is_included_in_update(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.execute.return_value = fake_result(one_or_none=None)

    await command_repository.update(7, AccountUpdate(nickname=None))

    sql = compile_sql(mocked_session.execute.await_args.args[0])
    assert sql.text.startswith("UPDATE accounts SET nickname=")
    assert sql.params["nickname"] is None


async def test_update__row_missing__returns_none(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.execute.return_value = fake_result(one_or_none=None)

    result = await command_repository.update(404, AccountUpdate(balance=1))

    assert result is None


async def test_bulk_update__empty_mapping__returns_empty_without_query(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    result = await command_repository.bulk_update({})

    assert result == []
    mocked_session.execute.assert_not_awaited()
    mocked_session.scalars.assert_not_awaited()


async def test_bulk_update__no_schema_has_changes__returns_empty_without_query(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    result = await command_repository.bulk_update(
        {1: AccountUpdate(), 2: AccountUpdate()}
    )

    assert result == []
    mocked_session.execute.assert_not_awaited()
    mocked_session.scalars.assert_not_awaited()


async def test_bulk_update__mixed_field_sets__sends_payload_grouped_and_sorted(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.scalars.return_value = fake_result()

    await command_repository.bulk_update(
        {
            5: AccountUpdate(balance=50),
            3: AccountUpdate(nickname="n"),
            2: AccountUpdate(balance=20),
        },
    )

    assert mocked_session.execute.await_args.args[1] == [
        {"balance": 20, "id": 2},
        {"balance": 50, "id": 5},
        {"nickname": "n", "id": 3},
    ]


async def test_bulk_update__some_schemas_unchanged__reloads_only_changed_ids(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.scalars.return_value = fake_result()

    await command_repository.bulk_update(
        {1: AccountUpdate(), 2: AccountUpdate(balance=1), 3: AccountUpdate(balance=2)},
    )

    statement = mocked_session.scalars.await_args.args[0]
    sql = compile_sql(statement)
    assert sorted(next(iter(sql.params.values()))) == [2, 3]  # type: ignore[call-overload]
    assert "ORDER BY accounts.id" in sql.text
    assert statement.get_execution_options()["populate_existing"] is True


async def test_bulk_update__integrity_error__does_not_reload_rows(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    mocked_session.execute.side_effect = build_integrity_error()

    with pytest.raises(UniqueFieldError):
        await command_repository.bulk_update({1: AccountUpdate(balance=1)})

    mocked_session.scalars.assert_not_awaited()
