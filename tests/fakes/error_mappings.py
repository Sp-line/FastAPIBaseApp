from app.constants.db import PostgresErrorCode
from app.exceptions.db import CheckError
from app.exceptions.db import DeleteError
from app.exceptions.db import ExclusionError
from app.exceptions.db import RelatedObjectNotFoundError
from app.exceptions.db import UniqueError
from app.exceptions.db import UniqueFieldError
from app.repositories.handlers.dto import ConstraintMapping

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
