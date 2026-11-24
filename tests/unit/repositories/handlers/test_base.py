from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.constants.db import PostgresErrorCode
from app.exceptions.db import CheckError
from app.exceptions.db import UniqueFieldError
from app.repositories.handlers.base import TableErrorHandler
from app.repositories.handlers.dto import ConstraintMapping
from tests.factories.integrity_error import build_integrity_error

UNIQUE = PostgresErrorCode.UNIQUE_VIOLATION
CHECK = PostgresErrorCode.CHECK_VIOLATION


def unique_mapping(
    constraint_name: str = "uq_widgets_name",
    code: PostgresErrorCode = UNIQUE,
) -> ConstraintMapping:
    return ConstraintMapping(
        code,
        constraint_name,
        lambda: UniqueFieldError("widgets", "name"),
    )


@pytest.fixture
def handler() -> TableErrorHandler:
    return TableErrorHandler(
        unique_mapping(),
        ConstraintMapping(
            CHECK,
            "ck_widgets_positive",
            lambda: CheckError("widgets", "id > 0"),
        ),
    )


def test_init__duplicate_code_and_constraint__raises_value_error() -> None:
    with pytest.raises(ValueError, match="Duplicate constraint mapping") as exc_info:
        TableErrorHandler(unique_mapping(), unique_mapping())

    assert "uq_widgets_name" in str(exc_info.value)


@pytest.mark.parametrize(
    "second",
    [
        unique_mapping("uq_widgets_other"),
        unique_mapping(code=PostgresErrorCode.EXCLUSION_VIOLATION),
    ],
    ids=["same_code_other_constraint", "same_constraint_other_code"],
)
def test_init__mappings_differ_by_one_key_part__accepts_both(
    second: ConstraintMapping,
) -> None:
    handler = TableErrorHandler(unique_mapping(), second)

    with pytest.raises(UniqueFieldError):
        handler.handle(build_integrity_error(second.error_code, "uq_widgets_name"))


def test_handle__registered_constraint__raises_mapped_error_chained_to_original(
    handler: TableErrorHandler,
) -> None:
    original = build_integrity_error(CHECK, "ck_widgets_positive")

    with pytest.raises(CheckError) as exc_info:
        handler.handle(original)

    assert exc_info.value.__cause__ is original


def test_handle__several_mappings__picks_the_matching_one(
    handler: TableErrorHandler,
) -> None:
    original = build_integrity_error(UNIQUE, "uq_widgets_name")

    with pytest.raises(UniqueFieldError):
        handler.handle(original)


def test_handle__registered_constraint__calls_only_matching_factory_once() -> None:
    matching = MagicMock(return_value=UniqueFieldError("widgets", "name"))
    other = MagicMock(return_value=CheckError("widgets", "id > 0"))
    handler = TableErrorHandler(
        ConstraintMapping(UNIQUE, "uq_widgets_name", matching),
        ConstraintMapping(CHECK, "ck_widgets_positive", other),
    )

    with pytest.raises(UniqueFieldError):
        handler.handle(build_integrity_error(UNIQUE, "uq_widgets_name"))

    matching.assert_called_once_with()
    other.assert_not_called()


def test_handle__registered_constraint__does_not_add_notes_to_original(
    handler: TableErrorHandler,
) -> None:
    original = build_integrity_error(UNIQUE, "uq_widgets_name")

    with pytest.raises(UniqueFieldError):
        handler.handle(original)

    assert not getattr(original, "__notes__", [])


def test_handle__raw_string_sqlstate__is_resolved_to_error_code(
    handler: TableErrorHandler,
) -> None:
    original = build_integrity_error("23505", "uq_widgets_name")

    with pytest.raises(UniqueFieldError):
        handler.handle(original)


def test_handle__unregistered_constraint__reraises_original_with_context_note(
    handler: TableErrorHandler,
) -> None:
    original = build_integrity_error(UNIQUE, "uq_widgets_unknown", "widgets")

    with pytest.raises(IntegrityError) as exc_info:
        handler.handle(original)

    assert exc_info.value is original
    assert original.__notes__ == [
        (
            "TableErrorHandler: unregistered constraint "
            "(code=23505, constraint=uq_widgets_unknown, table=widgets)"
        ),
    ]


def test_handle__registered_name_with_other_error_code__is_treated_as_unregistered(
    handler: TableErrorHandler,
) -> None:
    original = build_integrity_error(CHECK, "uq_widgets_name")

    with pytest.raises(IntegrityError) as exc_info:
        handler.handle(original)

    assert exc_info.value is original
    assert "unregistered constraint" in original.__notes__[0]


def test_handle__no_mappings__reraises_original_integrity_error() -> None:
    original = build_integrity_error()

    with pytest.raises(IntegrityError) as exc_info:
        TableErrorHandler().handle(original)

    assert exc_info.value is original


@pytest.mark.parametrize(
    ("error", "expected_reason"),
    [
        (
            build_integrity_error(with_cause=False),
            "missing orig.__cause__",
        ),
        (
            IntegrityError("INSERT", {}, None),  # type: ignore[arg-type]
            "missing orig.__cause__",
        ),
        (
            build_integrity_error(sqlstate=None),
            "missing fields: sqlstate",
        ),
        (
            build_integrity_error(constraint_name=None),
            "missing fields: constraint_name",
        ),
        (
            build_integrity_error(table_name=None),
            "missing fields: table_name",
        ),
        (
            build_integrity_error(constraint_name=None, table_name=None),
            "missing fields: constraint_name, table_name",
        ),
        (
            build_integrity_error(sqlstate=None, constraint_name=None, table_name=None),
            "missing fields: sqlstate, constraint_name, table_name",
        ),
        (
            build_integrity_error(sqlstate=23505),
            "missing fields: sqlstate",
        ),
        (
            build_integrity_error(sqlstate="99999"),
            "unknown PostgresErrorCode: '99999'",
        ),
    ],
    ids=[
        "no_cause",
        "no_orig",
        "no_sqlstate",
        "no_constraint_name",
        "no_table_name",
        "no_constraint_name_and_table_name",
        "nothing_available",
        "non_string_sqlstate",
        "unknown_sqlstate",
    ],
)
def test_handle__unparsable_error__reraises_original_with_reason_note(
    handler: TableErrorHandler,
    error: IntegrityError,
    expected_reason: str,
) -> None:
    with pytest.raises(IntegrityError) as exc_info:
        handler.handle(error)

    assert exc_info.value is error
    assert error.__notes__ == [
        f"TableErrorHandler: failed to parse IntegrityError ({expected_reason})",
    ]


def test_handle__unparsable_error__does_not_call_any_factory() -> None:
    factory = MagicMock()
    handler = TableErrorHandler(ConstraintMapping(UNIQUE, "uq_widgets_name", factory))

    with pytest.raises(IntegrityError):
        handler.handle(build_integrity_error(constraint_name=None))

    factory.assert_not_called()
