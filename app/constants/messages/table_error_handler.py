from enum import StrEnum


class TableErrorHandlerMessage(StrEnum):
    DUPLICATE_MAPPING = "Duplicate constraint mapping: {key}"
    PARSE_FAILED = "TableErrorHandler: failed to parse IntegrityError ({reason})"
    MISSING_CAUSE = "missing orig.__cause__"
    MISSING_FIELDS = "missing fields: {fields}"
    UNKNOWN_SQLSTATE = "unknown PostgresErrorCode: {sqlstate!r}"
    UNHANDLED_CONSTRAINT = (
        "TableErrorHandler: unregistered constraint "
        "(code={error_code}, constraint={constraint_name}, table={table_name})"
    )
