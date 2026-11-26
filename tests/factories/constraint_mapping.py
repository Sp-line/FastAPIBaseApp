from app.constants.db import PostgresErrorCode
from app.exceptions.db import UniqueFieldError
from app.repositories.handlers.dto import ConstraintMapping


def build_unique_mapping(
    constraint_name: str = "uq_widgets_name",
    code: PostgresErrorCode = PostgresErrorCode.UNIQUE_VIOLATION,
) -> ConstraintMapping:
    return ConstraintMapping(
        code,
        constraint_name,
        lambda: UniqueFieldError("widgets", "name"),
    )
