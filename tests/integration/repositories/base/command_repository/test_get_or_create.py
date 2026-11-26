from typing import TYPE_CHECKING

import pytest

from app.exceptions.db import CheckError
from tests.fakes.models import Account
from tests.fakes.models import Membership
from tests.fakes.schemas import AccountCreate
from tests.fakes.schemas import MembershipCreate
from tests.helpers.db import reload

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.typedefs import AccountRepository
    from tests.typedefs import CountRows
    from tests.typedefs import MakeAccount
    from tests.typedefs import MembershipRepository


pytestmark = pytest.mark.postgres


async def test_get_or_create__no_conflict__inserts_row_and_flags_created(
    account_repository: AccountRepository,
    db_session: AsyncSession,
) -> None:
    account, created = await account_repository.get_or_create(
        AccountCreate(email="a@x", balance=3),
        conflict_fields=("email",),
    )

    stored = await reload(db_session, Account, account.id)
    assert created is True
    assert stored is not None
    assert (stored.email, stored.balance) == ("a@x", 3)


async def test_get_or_create__conflict__returns_existing_row_without_overwriting(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    accounts_count: CountRows,
) -> None:
    existing = await make_account(email="a@x", balance=1, nickname="keep")

    account, created = await account_repository.get_or_create(
        AccountCreate(email="a@x", balance=99, nickname="ignored"),
        conflict_fields=("email",),
    )

    assert created is False
    assert account is existing
    assert (account.balance, account.nickname) == (1, "keep")
    assert await accounts_count() == 1


async def test_get_or_create__composite_conflict_fields__returns_existing_pair(
    membership_repository: MembershipRepository,
    membership: Membership,
) -> None:
    result, created = await membership_repository.get_or_create(
        MembershipCreate(account_id=membership.account_id, team=membership.team),
        conflict_fields=("account_id", "team"),
    )

    assert created is False
    assert result.id == membership.id


async def test_get_or_create__check_constraint_violated__raises_check_error(
    account_repository: AccountRepository,
) -> None:
    with pytest.raises(CheckError):
        await account_repository.get_or_create(
            AccountCreate(email="a@x", balance=-1),
            conflict_fields=("email",),
        )
