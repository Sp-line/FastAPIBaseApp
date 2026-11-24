from sqlalchemy.exc import IntegrityError

from app.constants.db import PostgresErrorCode
from tests.fakes.db_errors import FakeDriverCause
from tests.fakes.db_errors import FakeDriverError


def build_integrity_error(
    sqlstate: object = PostgresErrorCode.UNIQUE_VIOLATION,
    constraint_name: object = "uq_widgets_name",
    table_name: object = "widgets",
    *,
    with_cause: bool = True,
) -> IntegrityError:
    orig = FakeDriverError(sqlstate)
    if with_cause:
        orig.__cause__ = FakeDriverCause(constraint_name, table_name)
    return IntegrityError("INSERT INTO widgets", {}, orig)
