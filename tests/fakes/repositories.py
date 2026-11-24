from typing import TYPE_CHECKING

from sqlalchemy.exc import IntegrityError

from app.constants.db import PostgresErrorCode
from app.exceptions.db import CheckError
from app.exceptions.db import DeleteError
from app.exceptions.db import ExclusionError
from app.exceptions.db import RelatedObjectNotFoundError
from app.exceptions.db import UniqueError
from app.exceptions.db import UniqueFieldError
from app.repositories.handlers.base import TableErrorHandler
from app.repositories.handlers.dto import ConstraintMapping

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.fakes.models import Account
    from tests.fakes.models import Booking
    from tests.fakes.models import Invoice
    from tests.fakes.models import Membership

type Entity = Account | Membership | Invoice | Booking

FAKE_ERROR_MAPPINGS = (
    ConstraintMapping(
        PostgresErrorCode.UNIQUE_VIOLATION,
        "uq_accounts_email",
        lambda: UniqueFieldError("accounts", "email"),
    ),
    ConstraintMapping(
        PostgresErrorCode.UNIQUE_VIOLATION,
        "uq_memberships_team",
        lambda: UniqueError("memberships", ("account_id", "team")),
    ),
    ConstraintMapping(
        PostgresErrorCode.CHECK_VIOLATION,
        "ck_accounts_non_negative_balance",
        lambda: CheckError("accounts", "balance >= 0"),
    ),
    ConstraintMapping(
        PostgresErrorCode.FOREIGN_KEY_VIOLATION,
        "fk_memberships_account_id_accounts",
        lambda: RelatedObjectNotFoundError("memberships", "account_id"),
    ),
    ConstraintMapping(
        PostgresErrorCode.FOREIGN_KEY_VIOLATION,
        "fk_invoices_account_id_accounts",
        lambda: DeleteError("accounts", "invoices"),
    ),
    ConstraintMapping(
        PostgresErrorCode.EXCLUSION_VIOLATION,
        "ex_bookings_period",
        lambda: ExclusionError("bookings", ("period",)),
    ),
)


class FakeEntityRepository:
    def __init__(
        self,
        session: AsyncSession,
        *mappings: ConstraintMapping,
    ) -> None:
        self._session = session
        self._error_handler = TableErrorHandler(*(mappings or FAKE_ERROR_MAPPINGS))

    async def add(self, entity: Entity) -> None:
        self._session.add(entity)
        await self._flush()

    async def delete(self, entity: Entity) -> None:
        await self._session.delete(entity)
        await self._flush()

    async def _flush(self) -> None:
        try:
            await self._session.flush()
        except IntegrityError as exc:
            self._error_handler.handle(exc)
