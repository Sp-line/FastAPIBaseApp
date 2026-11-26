from typing import TYPE_CHECKING

from sqlalchemy.exc import IntegrityError

from app.repositories.handlers.base import TableErrorHandler
from tests.fakes.error_mappings import FAKE_ERROR_MAPPINGS

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from app.repositories.handlers.dto import ConstraintMapping
    from tests.typedefs import Entity


class FakeEntityRepository:
    def __init__(
        self,
        session: AsyncSession,
        *mappings: ConstraintMapping,
    ) -> None:
        self._session = session
        self._error_handler = TableErrorHandler(*(mappings or FAKE_ERROR_MAPPINGS))

    async def add(self, entity: Entity) -> None:
        self._session.add(entity)
        await self._flush()

    async def delete(self, entity: Entity) -> None:
        await self._session.delete(entity)
        await self._flush()

    async def _flush(self) -> None:
        try:
            await self._session.flush()
        except IntegrityError as exc:
            self._error_handler.handle(exc)
