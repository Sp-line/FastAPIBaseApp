from typing import TYPE_CHECKING

import pytest

from app.exceptions.db import CheckError
from tests.fakes.models import Account
from tests.fakes.schemas import AccountCreate
from tests.helpers.db import reload

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.typedefs import AccountRepository
    from tests.typedefs import CountRows
    from tests.typedefs import MakeAccount


pytestmark = pytest.mark.postgres


async def test_upsert__no_conflict__inserts_new_row(
    account_repository: AccountRepository,
    accounts_count: CountRows,
) -> None:
    result = await account_repository.upsert(
        AccountCreate(email="new@x", balance=3),
        conflict_fields=("email",),
    )

    assert (result.email, result.balance) == ("new@x", 3)
    assert await accounts_count() == 1


async def test_upsert__conflict__updates_existing_row_instead_of_inserting(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    db_session: AsyncSession,
    accounts_count: CountRows,
) -> None:
    existing = await make_account(email="a@x", balance=1, nickname="old")

    result = await account_repository.upsert(
        AccountCreate(email="a@x", balance=9, nickname="new"),
        conflict_fields=("email",),
    )

    stored = await reload(db_session, Account, existing.id)
    assert result.id == existing.id
    assert stored is not None
    assert (stored.balance, stored.nickname) == (9, "new")
    assert await accounts_count() == 1


async def test_upsert__explicit_update_fields__leaves_other_fields_untouched(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    await make_account(email="a@x", balance=1, nickname="keep")

    result = await account_repository.upsert(
        AccountCreate(email="a@x", balance=9, nickname="ignored"),
        conflict_fields=("email",),
        update_fields=("balance",),
    )

    assert (result.balance, result.nickname) == (9, "keep")


async def test_upsert__row_already_in_identity_map__refreshes_same_instance(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    existing = await make_account(email="a@x", balance=1)

    result = await account_repository.upsert(
        AccountCreate(email="a@x", balance=5),
        conflict_fields=("email",),
    )

    assert result is existing
    assert existing.balance == 5


async def test_upsert__check_constraint_violated__raises_check_error(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    await make_account(email="a@x")

    with pytest.raises(CheckError):
        await account_repository.upsert(
            AccountCreate(email="a@x", balance=-1),
            conflict_fields=("email",),
        )


async def test_bulk_upsert__mix_of_new_and_existing__inserts_and_updates_in_one_call(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    accounts_count: CountRows,
) -> None:
    existing = await make_account(email="old@x", balance=1)

    result = await account_repository.bulk_upsert(
        [
            AccountCreate(email="old@x", balance=10),
            AccountCreate(email="new@x", balance=20),
        ],
        conflict_fields=("email",),
    )

    balances = {row.email: row.balance for row in result}
    assert balances == {"old@x": 10, "new@x": 20}
    assert existing.balance == 10
    assert await accounts_count() == 2


async def test_bulk_upsert__explicit_update_fields__leaves_other_fields_untouched(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    await make_account(email="a@x", balance=1, nickname="keep")

    result = await account_repository.bulk_upsert(
        [AccountCreate(email="a@x", balance=7, nickname="ignored")],
        conflict_fields=("email",),
        update_fields=("balance",),
    )

    assert [(row.balance, row.nickname) for row in result] == [(7, "keep")]


async def test_bulk_upsert__empty_input__returns_empty_and_changes_nothing(
    account_repository: AccountRepository,
    accounts_count: CountRows,
) -> None:
    result = await account_repository.bulk_upsert([], conflict_fields=("email",))

    assert result == []
    assert await accounts_count() == 0


async def test_bulk_upsert__check_constraint_violated__raises_check_error(
    account_repository: AccountRepository,
) -> None:
    with pytest.raises(CheckError):
        await account_repository.bulk_upsert(
            [AccountCreate(email="a@x", balance=-1)],
            conflict_fields=("email",),
        )
