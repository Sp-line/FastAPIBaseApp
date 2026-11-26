from typing import TYPE_CHECKING

import pytest

from app.exceptions.db import CheckError
from app.exceptions.db import RelatedObjectNotFoundError
from app.exceptions.db import UniqueError
from app.exceptions.db import UniqueFieldError
from tests.fakes.models import Account
from tests.fakes.models import Membership
from tests.fakes.schemas import AccountCreate
from tests.fakes.schemas import MembershipCreate
from tests.helpers.db import atomically
from tests.helpers.db import reload

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.typedefs import AccountRepository
    from tests.typedefs import CountRows
    from tests.typedefs import MakeAccount
    from tests.typedefs import MembershipRepository


pytestmark = pytest.mark.postgres


async def test_create__valid_data__persists_row_and_returns_it_with_generated_id(
    account_repository: AccountRepository,
    db_session: AsyncSession,
) -> None:
    result = await account_repository.create(AccountCreate(email="a@x", balance=5))

    stored = await reload(db_session, Account, result.id)
    assert isinstance(result.id, int)
    assert stored is not None
    assert (stored.email, stored.balance, stored.nickname) == ("a@x", 5, None)


async def test_create__optional_fields_omitted__stores_schema_defaults(
    account_repository: AccountRepository,
) -> None:
    result = await account_repository.create(AccountCreate(email="a@x"))

    assert (result.balance, result.nickname) == (0, None)


async def test_create__duplicate_unique_field__raises_unique_field_error(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    existing = await make_account()

    with pytest.raises(UniqueFieldError) as exc_info:
        await account_repository.create(AccountCreate(email=existing.email))

    assert exc_info.value.field_name == "email"


async def test_create__check_constraint_violated__raises_check_error(
    account_repository: AccountRepository,
) -> None:
    with pytest.raises(CheckError):
        await account_repository.create(AccountCreate(email="a@x", balance=-1))


async def test_create__balance_on_check_boundary__is_accepted(
    account_repository: AccountRepository,
) -> None:
    result = await account_repository.create(AccountCreate(email="a@x", balance=0))

    assert result.balance == 0


async def test_create__missing_foreign_key_target__raises_related_not_found_error(
    membership_repository: MembershipRepository,
) -> None:
    with pytest.raises(RelatedObjectNotFoundError) as exc_info:
        await membership_repository.create(
            MembershipCreate(account_id=999_999, team="t"),
        )

    assert exc_info.value.field_name == "account_id"


async def test_create__duplicate_composite_key__raises_unique_error(
    membership_repository: MembershipRepository,
    membership: Membership,
) -> None:
    duplicate = MembershipCreate(account_id=membership.account_id, team=membership.team)

    with pytest.raises(UniqueError):
        await membership_repository.create(duplicate)


async def test_bulk_create__several_items__persists_all_and_returns_rows_with_ids(
    account_repository: AccountRepository,
    accounts_count: CountRows,
) -> None:
    result = await account_repository.bulk_create(
        [AccountCreate(email=f"u{i}@x", balance=i) for i in range(3)],
    )

    assert {row.email for row in result} == {"u0@x", "u1@x", "u2@x"}
    assert all(isinstance(row.id, int) for row in result)
    assert await accounts_count() == 3


async def test_bulk_create__sorted_by_parameter_order__returns_rows_in_input_order(
    account_repository: AccountRepository,
) -> None:
    emails = ["c@x", "a@x", "b@x"]

    result = await account_repository.bulk_create(
        [AccountCreate(email=email) for email in emails],
        sort_by_parameter_order=True,
    )

    assert [row.email for row in result] == emails


async def test_bulk_create__empty_input__returns_empty_and_inserts_nothing(
    account_repository: AccountRepository,
    accounts_count: CountRows,
) -> None:
    result = await account_repository.bulk_create([])

    assert result == []
    assert await accounts_count() == 0


async def test_bulk_create__duplicate_within_batch__raises_and_inserts_nothing(
    account_repository: AccountRepository,
    db_session: AsyncSession,
    accounts_count: CountRows,
) -> None:
    batch = [AccountCreate(email="same@x"), AccountCreate(email="same@x")]

    with pytest.raises(UniqueFieldError):
        await atomically(db_session, account_repository.bulk_create(batch))

    assert await accounts_count() == 0


async def test_bulk_create__one_item_conflicts_with_existing__inserts_nothing(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    db_session: AsyncSession,
    accounts_count: CountRows,
) -> None:
    existing = await make_account()
    batch = [AccountCreate(email="fresh@x"), AccountCreate(email=existing.email)]

    with pytest.raises(UniqueFieldError):
        await atomically(db_session, account_repository.bulk_create(batch))

    assert await accounts_count() == 1
