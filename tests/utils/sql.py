from typing import TYPE_CHECKING

from sqlalchemy.dialects import postgresql

if TYPE_CHECKING:
    from sqlalchemy.sql import ClauseElement


class CompiledSql:
    def __init__(self, statement: ClauseElement) -> None:
        compiled = statement.compile(dialect=postgresql.dialect())  # type: ignore[no-untyped-call]
        self.text = " ".join(str(compiled).split())
        self.params: dict[str, object] = dict(compiled.params)


def compile_sql(statement: ClauseElement) -> CompiledSql:
    return CompiledSql(statement)
