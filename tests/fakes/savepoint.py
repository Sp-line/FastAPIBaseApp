from unittest.mock import AsyncMock


class FakeSavepoint:
    def __init__(self, *, is_active: bool = True) -> None:
        self.is_active = is_active
        self.commit = AsyncMock()
        self.rollback = AsyncMock()
