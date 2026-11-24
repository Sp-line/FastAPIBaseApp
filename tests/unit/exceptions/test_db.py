import pytest

from app.exceptions.db import CheckError
from app.exceptions.db import DBError
from app.exceptions.db import DeleteError
from app.exceptions.db import ExclusionError
from app.exceptions.db import ObjectError
from app.exceptions.db import ObjectNotFoundError
from app.exceptions.db import RelatedObjectNotFoundError
from app.exceptions.db import UniqueError
from app.exceptions.db import UniqueFieldError


@pytest.mark.parametrize(
    ("kwargs", "expected_detail"),
    [
        ({"obj_id": 7}, "id=7"),
        ({"obj_id": 0}, "id=0"),
        ({"conditions": {"email": "a@x"}}, "conditions={'email': 'a@x'}"),
        ({"obj_id": 7, "conditions": {"email": "a@x"}}, "id=7"),
        ({"conditions": {}}, "specified parameters"),
        ({}, "specified parameters"),
    ],
    ids=[
        "obj_id",
        "zero_obj_id_is_not_treated_as_missing",
        "conditions",
        "obj_id_takes_precedence_over_conditions",
        "empty_conditions",
        "no_details",
    ],
)
def test_object_not_found_error__details_given__builds_message_from_best_detail(
    kwargs: dict[str, object],
    expected_detail: str,
) -> None:
    error = ObjectNotFoundError("widgets", **kwargs)  # type: ignore[arg-type]

    assert str(error) == (f"Object with {expected_detail} not found in table 'widgets'")


def test_object_not_found_error__details_given__exposes_lookup_attributes() -> None:
    conditions = {"email": "a@x"}

    error = ObjectNotFoundError("widgets", obj_id=7, conditions=conditions)

    assert (error.table_name, error.obj_id, error.conditions) == (
        "widgets",
        7,
        conditions,
    )


def test_unique_field_error__field_given__exposes_attributes_and_message() -> None:
    error = UniqueFieldError("accounts", "email")

    assert (error.table_name, error.field_name) == ("accounts", "email")
    assert str(error) == "Object with this 'email' already exists in table 'accounts'"


def test_unique_error__fields_given__joins_fields_in_message() -> None:
    error = UniqueError("memberships", ("account_id", "team"))

    assert error.fields == ("account_id", "team")
    assert str(error) == (
        "Object with fields 'account_id, team' already exists in table 'memberships'"
    )


def test_related_object_not_found_error__field_given__exposes_attributes() -> None:
    error = RelatedObjectNotFoundError("memberships", "account_id")

    assert (error.table_name, error.field_name) == ("memberships", "account_id")
    assert str(error) == (
        "Related object not found for field 'account_id' in table 'memberships'"
    )


def test_delete_error__tables_given__mentions_both_tables_in_message() -> None:
    error = DeleteError("accounts", "invoices")

    assert (error.table_name, error.referencing_table) == ("accounts", "invoices")
    assert "'accounts'" in str(error)
    assert "'invoices'" in str(error)


def test_exclusion_error__fields_given__joins_fields_in_message() -> None:
    error = ExclusionError("bookings", ("room_id", "period"))

    assert error.fields == ("room_id", "period")
    assert "'room_id, period'" in str(error)
    assert "'bookings'" in str(error)


def test_check_error__expression_given__includes_expression_in_message() -> None:
    error = CheckError("accounts", "balance >= 0")

    assert (error.table_name, error.expression) == ("accounts", "balance >= 0")
    assert "'balance >= 0'" in str(error)
    assert "'accounts'" in str(error)


@pytest.mark.parametrize(
    "error",
    [
        ObjectNotFoundError("t"),
        UniqueFieldError("t", "f"),
        UniqueError("t", ("a", "b")),
        RelatedObjectNotFoundError("t", "f"),
        DeleteError("t", "r"),
        ExclusionError("t", ("a",)),
        CheckError("t", "x > 0"),
    ],
    ids=[
        "object_not_found",
        "unique_field",
        "unique",
        "related_object_not_found",
        "delete",
        "exclusion",
        "check",
    ],
)
def test_db_errors__any_error__is_catchable_as_db_error(error: DBError) -> None:
    with pytest.raises(DBError):
        raise error


@pytest.mark.parametrize(
    "error",
    [ObjectNotFoundError("t"), RelatedObjectNotFoundError("t", "f")],
    ids=["object_not_found", "related_object_not_found"],
)
def test_object_errors__missing_object__are_catchable_as_object_error(
    error: DBError,
) -> None:
    with pytest.raises(ObjectError):
        raise error
