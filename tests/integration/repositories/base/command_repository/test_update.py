from typing import TYPE_CHECKING

import pytest

from app.exceptions.db import CheckError
from app.exceptions.db import UniqueFieldError
from tests.fakes.models import Account
from tests.fakes.schemas import AccountUpdate
from tests.helpers.db import reload

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.typedefs import AccountRepository
    from tests.typedefs import MakeAccount


pytestmark = pytest.mark.postgres


async def test_update__some_fields_set__changes_only_those_fields(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    db_session: AsyncSession,
) -> None:
    account = await make_account(balance=1, nickname="nick")

    result = await account_repository.update(account.id, AccountUpdate(balance=9))

    stored = await reload(db_session, Account, account.id)
    assert result is not None
    assert (result.balance, result.nickname) == (9, "nick")
    assert stored is not None
    assert (stored.balance, stored.nickname) == (9, "nick")


async def test_update__nullable_field_explicitly_none__clears_value(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    account = await make_account(nickname="nick")

    result = await account_repository.update(account.id, AccountUpdate(nickname=None))

    assert result is not None
    assert result.nickname is None


async def test_update__nullable_field_unset__keeps_value(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    account = await make_account(nickname="nick")

    result = await account_repository.update(account.id, AccountUpdate(balance=2))

    assert result is not None
    assert result.nickname == "nick"


async def test_update__other_rows_exist__leaves_them_untouched(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    db_session: AsyncSession,
) -> None:
    target = await make_account(balance=1)
    other = await make_account(balance=1)

    await account_repository.update(target.id, AccountUpdate(balance=50))

    stored_other = await reload(db_session, Account, other.id)
    assert stored_other is not None
    assert stored_other.balance == 1


async def test_update__missing_id__returns_none(
    account_repository: AccountRepository,
) -> None:
    result = await account_repository.update(999_999, AccountUpdate(balance=1))

    assert result is None


async def test_update__empty_payload_for_existing_row__returns_row_unchanged(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    account = await make_account(balance=4)

    result = await account_repository.update(account.id, AccountUpdate())

    assert result is not None
    assert (result.id, result.balance) == (account.id, 4)


async def test_update__empty_payload_for_missing_row__returns_none(
    account_repository: AccountRepository,
) -> None:
    result = await account_repository.update(999_999, AccountUpdate())

    assert result is None


async def test_update__row_already_in_identity_map__refreshes_same_instance(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    account = await make_account(balance=1)

    result = await account_repository.update(account.id, AccountUpdate(balance=77))

    assert result is account
    assert account.balance == 77


async def test_update__duplicate_unique_field__raises_unique_field_error(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    taken = await make_account()
    target = await make_account()

    with pytest.raises(UniqueFieldError):
        await account_repository.update(target.id, AccountUpdate(email=taken.email))


async def test_update__check_constraint_violated__raises_check_error(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    account = await make_account()

    with pytest.raises(CheckError):
        await account_repository.update(account.id, AccountUpdate(balance=-5))


async def test_bulk_update__same_fields_for_several_rows__updates_all_ordered_by_id(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    first = await make_account()
    second = await make_account()

    result = await account_repository.bulk_update(
        {
            second.id: AccountUpdate(balance=20),
            first.id: AccountUpdate(balance=10),
        },
    )

    assert [(row.id, row.balance) for row in result] == [
        (first.id, 10),
        (second.id, 20),
    ]


async def test_bulk_update__different_fields_per_row__applies_each_rows_own_fields(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    db_session: AsyncSession,
) -> None:
    first = await make_account(balance=1, nickname="keep")
    second = await make_account(balance=2, nickname="old")
    third = await make_account(balance=3)

    await account_repository.bulk_update(
        {
            first.id: AccountUpdate(balance=100),
            second.id: AccountUpdate(nickname="new"),
            third.id: AccountUpdate(balance=300, nickname="both"),
        },
    )

    stored = [
        await reload(db_session, Account, row.id) for row in (first, second, third)
    ]
    assert [(row.balance, row.nickname) for row in stored if row] == [
        (100, "keep"),
        (2, "new"),
        (300, "both"),
    ]


async def test_bulk_update__nullable_field_explicitly_none__clears_value(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    account = await make_account(nickname="nick")

    result = await account_repository.bulk_update(
        {account.id: AccountUpdate(nickname=None)}
    )

    assert [row.nickname for row in result] == [None]


async def test_bulk_update__unknown_id_among_known__ignores_unknown(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    account = await make_account()

    result = await account_repository.bulk_update(
        {account.id: AccountUpdate(balance=5), 999_999: AccountUpdate(balance=1)},
    )

    assert [(row.id, row.balance) for row in result] == [(account.id, 5)]


async def test_bulk_update__some_schemas_without_changes__skips_and_does_not_return_them(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    changed = await make_account(balance=1)
    unchanged = await make_account(balance=1)

    result = await account_repository.bulk_update(
        {changed.id: AccountUpdate(balance=2), unchanged.id: AccountUpdate()},
    )

    assert [row.id for row in result] == [changed.id]
    assert unchanged.balance == 1


@pytest.mark.parametrize(
    "payload",
    [{}, {1: AccountUpdate(), 2: AccountUpdate()}],
    ids=["empty_mapping", "all_schemas_without_changes"],
)
async def test_bulk_update__nothing_to_update__returns_empty(
    account_repository: AccountRepository,
    payload: dict[int, AccountUpdate],
) -> None:
    result = await account_repository.bulk_update(payload)

    assert result == []


async def test_bulk_update__rows_already_in_identity_map__refreshes_same_instances(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    account = await make_account(balance=1)

    result = await account_repository.bulk_update(
        {account.id: AccountUpdate(balance=42)}
    )

    assert result[0] is account
    assert account.balance == 42


async def test_bulk_update__duplicate_unique_field__raises_unique_field_error(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    taken = await make_account()
    target = await make_account()

    with pytest.raises(UniqueFieldError):
        await account_repository.bulk_update(
            {target.id: AccountUpdate(email=taken.email)}
        )
