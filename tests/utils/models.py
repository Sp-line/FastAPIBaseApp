from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from app.core.models.mixins import IntIdPkMixin


def ids_of(models: Iterable[IntIdPkMixin]) -> list[int]:
    return [model.id for model in models]
