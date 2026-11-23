from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

if TYPE_CHECKING:
    from tests.fakes.models import Widget


class FakeStream:
    def __init__(self, items: list[Widget], fail_after: int | None = None) -> None:
        self._items = items
        self._fail_after = fail_after
        self._iterator = iter(items)
        self._yielded = 0
        self.close = AsyncMock()

    def __aiter__(self) -> FakeStream:
        self._iterator = iter(self._items)
        self._yielded = 0
        return self

    async def __anext__(self) -> Widget:
        if self._fail_after is not None and self._yielded >= self._fail_after:
            msg = "stream broke"
            raise RuntimeError(msg)
        self._yielded += 1
        try:
            return next(self._iterator)
        except StopIteration:
            raise StopAsyncIteration from None
