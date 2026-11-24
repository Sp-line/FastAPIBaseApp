from typing import TYPE_CHECKING

import pytest
from sqlalchemy.dialects.postgresql import Range
from sqlalchemy.exc import IntegrityError

from app.constants.db import PostgresErrorCode
from app.exceptions.db import CheckError
from app.exceptions.db import DeleteError
from app.exceptions.db import ExclusionError
from app.exceptions.db import RelatedObjectNotFoundError
from app.exceptions.db import UniqueError
from app.exceptions.db import UniqueFieldError
from app.repositories.handlers.dto import ConstraintMapping
from tests.factories.constrained import BOOKING_LOWER
from tests.factories.constrained import BOOKING_UPPER
from tests.fakes.models import Account
from tests.fakes.models import Booking
from tests.fakes.models import Membership
from tests.fakes.repositories import FakeEntityRepository

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.postgres


@pytest.fixture
def repository(db_session: AsyncSession) -> FakeEntityRepository:
    return FakeEntityRepository(db_session)


async def test_handle__duplicate_unique_column__raises_unique_field_error(
    repository: FakeEntityRepository,
    account: Account,
) -> None:
    duplicate = Account(email=account.email, balance=0)

    with pytest.raises(UniqueFieldError) as exc_info:
        await repository.add(duplicate)

    assert exc_info.value.field_name == "email"
    assert isinstance(exc_info.value.__cause__, IntegrityError)


async def test_handle__duplicate_composite_unique__raises_unique_error(
    repository: FakeEntityRepository,
    membership: Membership,
) -> None:
    duplicate = Membership(account_id=membership.account_id, team=membership.team)

    with pytest.raises(UniqueError) as exc_info:
        await repository.add(duplicate)

    assert exc_info.value.fields == ("account_id", "team")


async def test_handle__check_constraint_violated__raises_check_error(
    repository: FakeEntityRepository,
) -> None:
    invalid = Account(email="check@example.com", balance=-1)

    with pytest.raises(CheckError):
        await repository.add(invalid)


async def test_handle__missing_foreign_key_target__raises_related_not_found_error(
    repository: FakeEntityRepository,
) -> None:
    orphan = Membership(account_id=999_999, team="orphans")

    with pytest.raises(RelatedObjectNotFoundError) as exc_info:
        await repository.add(orphan)

    assert exc_info.value.field_name == "account_id"


@pytest.mark.usefixtures("invoice")
async def test_handle__delete_referenced_by_restrict_fk__raises_delete_error(
    repository: FakeEntityRepository,
    account: Account,
) -> None:
    with pytest.raises(DeleteError) as exc_info:
        await repository.delete(account)

    assert exc_info.value.referencing_table == "invoices"


@pytest.mark.usefixtures("booking")
async def test_handle__overlapping_range__raises_exclusion_error(
    repository: FakeEntityRepository,
) -> None:
    overlapping = Booking(period=Range(BOOKING_LOWER + 1, BOOKING_UPPER + 10))

    with pytest.raises(ExclusionError):
        await repository.add(overlapping)


@pytest.mark.usefixtures("booking")
async def test_handle__non_overlapping_range__does_not_raise(
    repository: FakeEntityRepository,
) -> None:
    adjacent = Booking(period=Range(BOOKING_UPPER, BOOKING_UPPER + 10))

    await repository.add(adjacent)

    assert adjacent.id is not None


async def test_handle__constraint_without_mapping__reraises_integrity_error_with_note(
    db_session: AsyncSession,
    account: Account,
) -> None:
    unrelated = ConstraintMapping(
        PostgresErrorCode.CHECK_VIOLATION,
        "ck_other",
        lambda: CheckError("other", "x > 0"),
    )
    repository = FakeEntityRepository(db_session, unrelated)

    with pytest.raises(IntegrityError) as exc_info:
        await repository.add(Account(email=account.email, balance=0))

    assert "unregistered constraint" in exc_info.value.__notes__[0]
    assert "table=accounts" in exc_info.value.__notes__[0]


async def test_handle__not_null_violation__reraises_integrity_error_with_note(
    repository: FakeEntityRepository,
    account: Account,
) -> None:
    nameless = Membership(account_id=account.id, team=None)

    with pytest.raises(IntegrityError) as exc_info:
        await repository.add(nameless)

    assert exc_info.value.__notes__
