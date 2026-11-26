import asyncio
from typing import TYPE_CHECKING

import pytest

from tests.helpers.uow import raise_inside

if TYPE_CHECKING:
    from unittest.mock import AsyncMock

    from app.repositories.uow import UnitOfWork
    from tests.fakes.savepoint import FakeSavepoint


async def test_aenter__outermost_block__returns_self_without_savepoint(
    uow: UnitOfWork,
    uow_session: AsyncMock,
) -> None:
    async with uow as entered:
        assert entered is uow

    uow_session.begin_nested.assert_not_called()


async def test_aexit__outermost_block_succeeds__commits_session(
    uow: UnitOfWork,
    uow_session: AsyncMock,
) -> None:
    async with uow:
        pass

    uow_session.commit.assert_awaited_once()
    uow_session.rollback.assert_not_awaited()


@pytest.mark.parametrize(
    "error",
    [ValueError("boom"), asyncio.CancelledError()],
    ids=["exception", "cancellation"],
)
async def test_aexit__outermost_block_fails__rolls_back_and_propagates(
    uow: UnitOfWork,
    uow_session: AsyncMock,
    error: BaseException,
) -> None:
    with pytest.raises(type(error)):
        await raise_inside(uow, error)

    uow_session.rollback.assert_awaited_once()
    uow_session.commit.assert_not_awaited()


async def test_aenter__nested_block__opens_savepoint_and_returns_self(
    uow: UnitOfWork,
    uow_session: AsyncMock,
    savepoints: list[FakeSavepoint],
) -> None:
    async with uow:
        async with uow as inner:
            assert inner is uow

        assert len(savepoints) == 1

    uow_session.begin_nested.assert_called_once()


async def test_aexit__nested_block_succeeds__commits_savepoint_but_not_session(
    uow: UnitOfWork,
    uow_session: AsyncMock,
    savepoints: list[FakeSavepoint],
) -> None:
    async with uow:
        async with uow:
            pass

        uow_session.commit.assert_not_awaited()

    savepoints[0].commit.assert_awaited_once()
    savepoints[0].rollback.assert_not_awaited()
    uow_session.commit.assert_awaited_once()


async def test_aexit__nested_block_fails_and_is_handled__outer_block_still_commits(
    uow: UnitOfWork,
    uow_session: AsyncMock,
    savepoints: list[FakeSavepoint],
) -> None:
    async with uow:
        with pytest.raises(ValueError, match="boom"):
            await raise_inside(uow)

    savepoints[0].rollback.assert_awaited_once()
    savepoints[0].commit.assert_not_awaited()
    uow_session.rollback.assert_not_awaited()
    uow_session.commit.assert_awaited_once()


async def test_aexit__nested_block_fails_and_is_not_handled__everything_rolls_back(
    uow: UnitOfWork,
    uow_session: AsyncMock,
    savepoints: list[FakeSavepoint],
) -> None:
    async def outer_with_failing_inner() -> None:
        async with uow:
            await raise_inside(uow)

    with pytest.raises(ValueError, match="boom"):
        await outer_with_failing_inner()

    savepoints[0].rollback.assert_awaited_once()
    uow_session.rollback.assert_awaited_once()
    uow_session.commit.assert_not_awaited()


async def test_aexit__savepoint_already_inactive__does_not_roll_it_back_again(
    uow: UnitOfWork,
    uow_session: AsyncMock,
    savepoints: list[FakeSavepoint],
) -> None:
    async def fail_after_savepoint_closed() -> None:
        async with uow:
            savepoints[0].is_active = False
            msg = "boom"
            raise ValueError(msg)

    async with uow:
        with pytest.raises(ValueError, match="boom"):
            await fail_after_savepoint_closed()

    savepoints[0].rollback.assert_not_awaited()
    uow_session.commit.assert_awaited_once()


async def test_aexit__deeply_nested_innermost_fails__only_innermost_savepoint_rolls_back(
    uow: UnitOfWork,
    uow_session: AsyncMock,
    savepoints: list[FakeSavepoint],
) -> None:
    async with uow, uow:
        with pytest.raises(ValueError, match="boom"):
            await raise_inside(uow)

    first, second = savepoints
    second.rollback.assert_awaited_once()
    first.commit.assert_awaited_once()
    first.rollback.assert_not_awaited()
    uow_session.commit.assert_awaited_once()


async def test_aexit__sibling_nested_blocks__each_gets_its_own_savepoint(
    uow: UnitOfWork,
    savepoints: list[FakeSavepoint],
) -> None:
    async with uow:
        async with uow:
            pass
        with pytest.raises(ValueError, match="boom"):
            await raise_inside(uow)

    first, second = savepoints
    first.commit.assert_awaited_once()
    first.rollback.assert_not_awaited()
    second.rollback.assert_awaited_once()
    second.commit.assert_not_awaited()


async def test_reuse__after_completed_block__next_block_is_outermost_again(
    uow: UnitOfWork,
    uow_session: AsyncMock,
) -> None:
    async with uow:
        pass

    async with uow:
        pass

    uow_session.begin_nested.assert_not_called()
    assert uow_session.commit.await_count == 2


async def test_reuse__after_failed_block__next_block_is_outermost_again(
    uow: UnitOfWork,
    uow_session: AsyncMock,
) -> None:
    with pytest.raises(ValueError, match="boom"):
        await raise_inside(uow)

    async with uow:
        pass

    uow_session.begin_nested.assert_not_called()
    uow_session.rollback.assert_awaited_once()
    uow_session.commit.assert_awaited_once()


async def test_aexit__commit_fails__error_propagates_and_uow_stays_reusable(
    uow: UnitOfWork,
    uow_session: AsyncMock,
) -> None:
    uow_session.commit.side_effect = [ConnectionError("commit failed"), None]

    with pytest.raises(ConnectionError):
        async with uow:
            pass

    async with uow:
        pass

    uow_session.begin_nested.assert_not_called()


async def test_aenter__savepoint_cannot_be_opened__error_rolls_back_outer_block(
    uow: UnitOfWork,
    uow_session: AsyncMock,
) -> None:
    async def outer_with_broken_inner() -> None:
        async with uow, uow:
            pass

    uow_session.begin_nested.side_effect = ConnectionError("no savepoint")

    with pytest.raises(ConnectionError):
        await outer_with_broken_inner()

    uow_session.rollback.assert_awaited_once()
    uow_session.commit.assert_not_awaited()
