from dataclasses import dataclass
from typing import TYPE_CHECKING

from app.core.models.mixins import IntIdPkMixin

if TYPE_CHECKING:
    from collections.abc import Sequence


@dataclass(frozen=True, slots=True)
class CursorPage[TModel: IntIdPkMixin]:
    items: Sequence[TModel]
    next_cursor: int | None
