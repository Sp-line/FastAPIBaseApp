from typing import TYPE_CHECKING
from typing import Any

from sqlalchemy import select

from tests.factories.widget import build_widgets

if TYPE_CHECKING:
    from collections.abc import Awaitable

    from sqlalchemy.ext.asyncio import AsyncSession


async def atomically(session: AsyncSession, operation: Awaitable[Any]) -> None:
    async with session.begin_nested():
        await operation


async def reload[TModel](
    session: AsyncSession,
    model: type[TModel],
    obj_id: int,
) -> TModel | None:
    stmt = (
        select(model)
        .where(model.id == obj_id)  # type: ignore[attr-defined]
        .execution_options(populate_existing=True)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def seed_widgets(session: AsyncSession, *obj_ids: int) -> None:
    session.add_all(build_widgets(*obj_ids))
    await session.flush()
    session.expunge_all()
