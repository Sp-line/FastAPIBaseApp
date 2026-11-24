from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from app.constants.db import PostgresErrorCode
    from app.exceptions.db import DBError

type ErrorFactory = Callable[[], DBError]


@dataclass(slots=True, frozen=True)
class ConstraintMapping:
    error_code: PostgresErrorCode
    constraint_name: str
    error_factory: ErrorFactory
