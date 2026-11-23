from typing import TYPE_CHECKING

from sqlalchemy import exists
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.dto import CursorPage

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from collections.abc import Iterable
    from collections.abc import Sequence

    from app.core.models.mixins import IntIdPkMixin


class QueryRepository[
    TModel: IntIdPkMixin,
    TSession: AsyncSession = AsyncSession,
]:
    def __init__(self, model: type[TModel], session: TSession) -> None:
        self._model = model
        self._session = session

    async def get_by_id(
        self,
        obj_id: int,
        *,
        for_update: bool = False,
    ) -> TModel | None:
        return await self._session.get(
            self._model,
            obj_id,
            with_for_update=for_update,
        )

    async def get_all(self, skip: int = 0, limit: int = 100) -> Sequence[TModel]:
        stmt = select(self._model).order_by(self._model.id).offset(skip).limit(limit)
        result = await self._session.scalars(stmt)
        return result.all()

    async def get_by_ids(self, obj_ids: Iterable[int]) -> Sequence[TModel]:
        unique_ids = set(obj_ids)
        if not unique_ids:
            return []

        stmt = (
            select(self._model)
            .where(self._model.id.in_(unique_ids))
            .order_by(self._model.id)
        )
        result = await self._session.scalars(stmt)
        return result.all()

    async def stream_all(self, batch_size: int = 1000) -> AsyncIterator[TModel]:
        stmt = (
            select(self._model)
            .order_by(self._model.id)
            .execution_options(yield_per=batch_size)
        )
        stream = await self._session.stream_scalars(stmt)

        try:
            async for item in stream:
                yield item
        finally:
            await stream.close()

    async def get_page_by_cursor(
        self,
        cursor: int | None = None,
        limit: int = 100,
    ) -> CursorPage[TModel]:
        stmt = select(self._model).order_by(self._model.id).limit(limit + 1)
        if cursor is not None:
            stmt = stmt.where(self._model.id > cursor)

        result = await self._session.scalars(stmt)
        objs = result.all()

        items = objs[:limit]
        has_more = len(objs) > limit
        next_cursor = items[-1].id if has_more and items else None

        return CursorPage(items=items, next_cursor=next_cursor)

    async def exists(self, obj_id: int) -> bool:
        stmt = select(exists().where(self._model.id == obj_id))
        result = await self._session.scalar(stmt)
        return bool(result)

    async def count(self) -> int:
        stmt = select(func.count(self._model.id))
        result = await self._session.scalar(stmt)
        return result or 0
