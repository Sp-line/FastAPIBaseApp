from typing import TYPE_CHECKING

from tests.fakes.errors import BoomError

if TYPE_CHECKING:
    from collections.abc import Awaitable

    from app.repositories.uow import UnitOfWork


async def raise_inside(uow: UnitOfWork, error: BaseException | None = None) -> None:
    async with uow:
        raise error or ValueError("boom")


async def fail_after(uow: UnitOfWork, work: Awaitable[None]) -> None:
    async with uow:
        await work
        raise BoomError
