import pytest

from app.core.config import settings
from app.core.models.base import Base
from tests.fakes.models import Account
from tests.fakes.models import Booking
from tests.fakes.models import Invoice
from tests.fakes.models import Membership
from tests.fakes.models import Widget


@pytest.mark.parametrize(
    ("model", "expected_table"),
    [
        (Widget, "widgets"),
        (Account, "accounts"),
        (Membership, "memberships"),
        (Invoice, "invoices"),
        (Booking, "bookings"),
    ],
    ids=["widget", "account", "membership", "invoice", "booking"],
)
def test_tablename__model_declared__is_snake_case_class_name_with_plural_suffix(
    model: type[Base],
    expected_table: str,
) -> None:
    assert model.__tablename__ == expected_table
    assert expected_table in Base.metadata.tables


def test_metadata__declared__uses_configured_naming_convention() -> None:
    assert Base.metadata.naming_convention == settings.db.naming_convention


def test_base__declared__is_not_mapped_to_a_table_itself() -> None:
    assert not hasattr(Base, "__table__")
    assert "bases" not in Base.metadata.tables


def test_constraints__unnamed_declared__follow_naming_convention() -> None:
    table = Base.metadata.tables["accounts"]
    constraint_names = {constraint.name for constraint in table.constraints}

    assert {"pk_accounts", "uq_accounts_email"} <= constraint_names
