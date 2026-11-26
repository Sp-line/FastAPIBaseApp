import contextlib
from typing import TYPE_CHECKING

import pytest

from app.exceptions.db import UniqueFieldError

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from app.repositories.uow import UnitOfWork
    from tests.typedefs import AccountRepository
    from tests.typedefs import ReadEmails
from tests.constants import SEED_EMAIL
from tests.fakes.errors import BoomError
from tests.helpers.accounts import create_account
from tests.helpers.uow import fail_after

pytestmark = pytest.mark.postgres


async def test_aexit__block_succeeds__persists_rows_after_commit(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    db_session: AsyncSession,
    account_emails: ReadEmails,
) -> None:
    async with db_uow:
        await create_account(account_repository, "new@example.com")

    await db_session.rollback()
    assert "new@example.com" in await account_emails()


@pytest.mark.usefixtures("committed_account")
async def test_aexit__block_raises__discards_uncommitted_rows(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
) -> None:
    with pytest.raises(BoomError):
        await fail_after(db_uow, create_account(account_repository, "lost@example.com"))

    assert await account_emails() == {SEED_EMAIL}


@pytest.mark.usefixtures("committed_account")
async def test_aexit__block_raises__keeps_previously_committed_rows(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
) -> None:
    with pytest.raises(BoomError):
        await fail_after(db_uow, create_account(account_repository, "lost@example.com"))

    assert SEED_EMAIL in await account_emails()


@pytest.mark.usefixtures("committed_account")
async def test_aexit__db_error_inside_block__rolls_back_and_propagates_domain_error(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
) -> None:
    async def duplicate_after_new() -> None:
        await create_account(account_repository, "first@example.com")
        await create_account(account_repository, SEED_EMAIL)

    with pytest.raises(UniqueFieldError):
        async with db_uow:
            await duplicate_after_new()

    assert await account_emails() == {SEED_EMAIL}


async def test_aexit__nested_block_raises_and_is_caught__keeps_outer_rows(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
    db_session: AsyncSession,
) -> None:
    async with db_uow:
        await create_account(account_repository, "outer@example.com")
        with contextlib.suppress(BoomError):
            await fail_after(
                db_uow, create_account(account_repository, "inner@example.com")
            )

    await db_session.rollback()
    assert await account_emails() == {"outer@example.com"}


@pytest.mark.usefixtures("committed_account")
async def test_aexit__nested_db_error_is_caught__outer_transaction_still_usable(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
    db_session: AsyncSession,
) -> None:
    async with db_uow:
        await create_account(account_repository, "outer@example.com")
        try:
            async with db_uow:
                await create_account(account_repository, SEED_EMAIL)
        except UniqueFieldError:
            pass
        await create_account(account_repository, "after@example.com")

    await db_session.rollback()
    assert await account_emails() == {
        SEED_EMAIL,
        "outer@example.com",
        "after@example.com",
    }


async def test_aexit__nested_block_succeeds__rows_persist_with_outer_commit(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
    db_session: AsyncSession,
) -> None:
    async with db_uow:
        async with db_uow:
            await create_account(account_repository, "inner@example.com")
        await create_account(account_repository, "outer@example.com")

    await db_session.rollback()
    assert await account_emails() == {"inner@example.com", "outer@example.com"}


@pytest.mark.usefixtures("committed_account")
async def test_aexit__nested_succeeds_then_outer_raises__rolls_back_everything(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
) -> None:
    async def nested_then_boom() -> None:
        async with db_uow:
            await create_account(account_repository, "inner@example.com")
        raise BoomError

    with pytest.raises(BoomError):
        async with db_uow:
            await nested_then_boom()

    assert await account_emails() == {SEED_EMAIL}


@pytest.mark.usefixtures("committed_account")
async def test_aexit__nested_exception_propagates_to_outer__rolls_back_everything(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
) -> None:
    async def outer_then_failing_inner() -> None:
        await create_account(account_repository, "outer@example.com")
        async with db_uow:
            await create_account(account_repository, "inner@example.com")
            raise BoomError

    with pytest.raises(BoomError):
        async with db_uow:
            await outer_then_failing_inner()

    assert await account_emails() == {SEED_EMAIL}


@pytest.mark.usefixtures("committed_account")
async def test_aenter__reused_after_rollback__commits_next_block(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
    db_session: AsyncSession,
) -> None:
    with pytest.raises(BoomError):
        await fail_after(db_uow, create_account(account_repository, "lost@example.com"))

    async with db_uow:
        await create_account(account_repository, "kept@example.com")

    await db_session.rollback()
    assert await account_emails() == {SEED_EMAIL, "kept@example.com"}


async def test_aexit__sibling_nested_blocks__only_failed_one_is_rolled_back(
    db_uow: UnitOfWork,
    account_repository: AccountRepository,
    account_emails: ReadEmails,
    db_session: AsyncSession,
) -> None:
    async with db_uow:
        async with db_uow:
            await create_account(account_repository, "good@example.com")
        with contextlib.suppress(BoomError):
            await fail_after(
                db_uow, create_account(account_repository, "bad@example.com")
            )

    await db_session.rollback()
    assert await account_emails() == {"good@example.com"}
