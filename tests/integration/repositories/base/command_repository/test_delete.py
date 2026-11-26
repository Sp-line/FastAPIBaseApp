from typing import TYPE_CHECKING

import pytest

from app.exceptions.db import DeleteError
from tests.fakes.models import Account
from tests.fakes.models import Invoice
from tests.helpers.db import atomically
from tests.helpers.db import reload

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.typedefs import AccountRepository
    from tests.typedefs import CountRows
    from tests.typedefs import MakeAccount


pytestmark = pytest.mark.postgres


async def test_delete__existing_id__removes_row_and_returns_id(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    db_session: AsyncSession,
) -> None:
    account = await make_account()
    survivor = await make_account()

    result = await account_repository.delete(account.id)

    assert result == account.id
    assert await reload(db_session, Account, account.id) is None
    assert await reload(db_session, Account, survivor.id) is not None


async def test_delete__missing_id__returns_none(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    accounts_count: CountRows,
) -> None:
    await make_account()

    result = await account_repository.delete(999_999)

    assert result is None
    assert await accounts_count() == 1


@pytest.mark.usefixtures("invoice")
async def test_delete__row_referenced_by_foreign_key__raises_delete_error(
    account_repository: AccountRepository,
    account: Account,
) -> None:
    with pytest.raises(DeleteError) as exc_info:
        await account_repository.delete(account.id)

    assert exc_info.value.referencing_table == "invoices"


async def test_bulk_delete__existing_ids__removes_rows_and_returns_their_ids(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    accounts_count: CountRows,
) -> None:
    first = await make_account()
    second = await make_account()
    survivor = await make_account()

    result = await account_repository.bulk_delete([first.id, second.id])

    assert sorted(result) == sorted([first.id, second.id])
    assert await accounts_count() == 1
    assert survivor.id not in result


async def test_bulk_delete__unknown_and_duplicate_ids__returns_only_deleted_once(
    account_repository: AccountRepository,
    make_account: MakeAccount,
) -> None:
    account = await make_account()

    result = await account_repository.bulk_delete([account.id, account.id, 999_999])

    assert result == [account.id]


async def test_bulk_delete__empty_input__returns_empty_and_deletes_nothing(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    accounts_count: CountRows,
) -> None:
    await make_account()

    result = await account_repository.bulk_delete([])

    assert result == []
    assert await accounts_count() == 1


async def test_bulk_delete__one_row_referenced__raises_and_deletes_nothing(
    account_repository: AccountRepository,
    make_account: MakeAccount,
    invoice: Invoice,
    db_session: AsyncSession,
    accounts_count: CountRows,
) -> None:
    free = await make_account()
    count_before = await accounts_count()

    with pytest.raises(DeleteError):
        await atomically(
            db_session,
            account_repository.bulk_delete([free.id, invoice.account_id]),
        )

    assert await accounts_count() == count_before
