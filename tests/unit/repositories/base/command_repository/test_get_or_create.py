from typing import TYPE_CHECKING

from tests.fakes.models import Account
from tests.fakes.schemas import AccountCreate
from tests.utils.sql import compile_sql

if TYPE_CHECKING:
    from unittest.mock import AsyncMock

    from tests.typedefs import AccountRepository
from tests.fakes.results import fake_result


async def test_get_or_create__row_inserted__returns_it_flagged_created(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    account = Account(id=1, email="a@x")
    mocked_session.execute.return_value = fake_result(one_or_none=account)

    result = await command_repository.get_or_create(
        AccountCreate(email="a@x"),
        conflict_fields=("email",),
    )

    sql = compile_sql(mocked_session.execute.await_args.args[0])
    assert result == (account, True)
    mocked_session.execute.assert_awaited_once()
    assert "ON CONFLICT (email) DO NOTHING" in sql.text


async def test_get_or_create__conflict__selects_existing_row_by_conflict_fields(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
) -> None:
    existing = Account(id=1, email="a@x")
    mocked_session.execute.side_effect = [
        fake_result(one_or_none=None),
        fake_result(one=existing),
    ]

    result = await command_repository.get_or_create(
        AccountCreate(email="a@x", balance=9),
        conflict_fields=("email",),
    )

    select_statement = mocked_session.execute.await_args_list[1].args[0]
    sql = compile_sql(select_statement)
    assert result == (existing, False)
    assert sql.text.startswith("SELECT")
    assert sql.params == {"email_1": "a@x"}
    assert select_statement.get_execution_options()["populate_existing"] is True
