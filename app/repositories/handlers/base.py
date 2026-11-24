from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Protocol

from app.constants.db import PostgresErrorCode
from app.constants.messages.table_error_handler import TableErrorHandlerMessage
from app.repositories.handlers.dto import ConstraintMapping
from app.repositories.handlers.dto import ErrorFactory

if TYPE_CHECKING:
    from typing import NoReturn

    from sqlalchemy.exc import IntegrityError

type _ConstraintMap = dict[_ConstraintKey, ErrorFactory]


class _ConstraintKeyProtocol(Protocol):
    @property
    def error_code(self) -> PostgresErrorCode: ...

    @property
    def constraint_name(self) -> str: ...


@dataclass(slots=True, frozen=True)
class _ConstraintKey:
    error_code: PostgresErrorCode
    constraint_name: str


@dataclass(slots=True, frozen=True)
class _IntegrityErrorData:
    error_code: PostgresErrorCode
    constraint_name: str
    table_name: str


@dataclass(slots=True, frozen=True)
class _ParseFailure:
    reason: str


class TableErrorHandler:
    def __init__(self, *mappings: ConstraintMapping) -> None:
        self._mappings_map: _ConstraintMap = self._build_mappings_map(*mappings)

    def _build_mappings_map(
        self,
        *mappings: ConstraintMapping,
    ) -> _ConstraintMap:
        mappings_map: _ConstraintMap = {}

        for mapping in mappings:
            key = self._build_constraint_key(mapping)
            if key in mappings_map:
                raise ValueError(
                    TableErrorHandlerMessage.DUPLICATE_MAPPING.format(key=key)
                )
            mappings_map[key] = mapping.error_factory

        return mappings_map

    @staticmethod
    def _parse_integrity_error(
        exc: IntegrityError,
    ) -> _IntegrityErrorData | _ParseFailure:
        cause = getattr(exc.orig, "__cause__", None)
        if cause is None:
            return _ParseFailure(TableErrorHandlerMessage.MISSING_CAUSE)

        raw_sqlstate = getattr(exc.orig, "sqlstate", None)
        raw_constraint = getattr(cause, "constraint_name", None)
        raw_table = getattr(cause, "table_name", None)

        if not (
            isinstance(raw_sqlstate, str)
            and isinstance(raw_constraint, str)
            and isinstance(raw_table, str)
        ):
            missing_fields = [
                name
                for name, value in (
                    ("sqlstate", raw_sqlstate),
                    ("constraint_name", raw_constraint),
                    ("table_name", raw_table),
                )
                if not isinstance(value, str)
            ]
            return _ParseFailure(
                TableErrorHandlerMessage.MISSING_FIELDS.format(
                    fields=", ".join(missing_fields)
                )
            )

        try:
            error_code = PostgresErrorCode(raw_sqlstate)
        except ValueError:
            return _ParseFailure(
                TableErrorHandlerMessage.UNKNOWN_SQLSTATE.format(sqlstate=raw_sqlstate)
            )

        return _IntegrityErrorData(
            error_code=error_code,
            constraint_name=raw_constraint,
            table_name=raw_table,
        )

    @staticmethod
    def _build_constraint_key(key_data: _ConstraintKeyProtocol) -> _ConstraintKey:
        return _ConstraintKey(
            error_code=key_data.error_code,
            constraint_name=key_data.constraint_name,
        )

    def handle(self, exc: IntegrityError) -> NoReturn:
        parsed = self._parse_integrity_error(exc)
        if isinstance(parsed, _ParseFailure):
            exc.add_note(
                TableErrorHandlerMessage.PARSE_FAILED.format(reason=parsed.reason)
            )
            raise exc

        key = self._build_constraint_key(parsed)

        if error_factory := self._mappings_map.get(key):
            raise error_factory() from exc

        exc.add_note(
            TableErrorHandlerMessage.UNHANDLED_CONSTRAINT.format(
                error_code=parsed.error_code,
                constraint_name=parsed.constraint_name,
                table_name=parsed.table_name,
            ),
        )
        raise exc
