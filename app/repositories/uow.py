from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession  # noqa: TC002

if TYPE_CHECKING:
    from types import TracebackType
    from typing import Self

    from sqlalchemy.ext.asyncio import AsyncSessionTransaction


class UnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._active = False
        self._savepoints: list[AsyncSessionTransaction] = []

    async def __aenter__(self) -> Self:
        if not self._active:
            self._active = True
            return self

        savepoint = await self._session.begin_nested()
        self._savepoints.append(savepoint)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._savepoints:
            savepoint = self._savepoints.pop()
            if exc_type is not None:
                if savepoint.is_active:
                    await savepoint.rollback()
            else:
                await savepoint.commit()
            return

        self._active = False
        if exc_type is not None:
            await self._session.rollback()
        else:
            await self._session.commit()
