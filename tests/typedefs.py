from collections.abc import Awaitable
from collections.abc import Callable
from typing import TYPE_CHECKING

from app.repositories.base import CommandRepository
from app.repositories.base import QueryRepository

if TYPE_CHECKING:
    from fastapi.responses import JSONResponse

    from tests.fakes.models import Account
    from tests.fakes.models import Booking
    from tests.fakes.models import Invoice
    from tests.fakes.models import Membership
    from tests.fakes.models import Widget
    from tests.fakes.schemas import AccountCreate
    from tests.fakes.schemas import AccountUpdate
    from tests.fakes.schemas import MembershipCreate
    from tests.fakes.schemas import MembershipUpdate

type Entity = Account | Membership | Invoice | Booking

type WidgetQueryRepository = QueryRepository[Widget]
type AccountRepository = CommandRepository[Account, AccountCreate, AccountUpdate]
type MembershipRepository = CommandRepository[
    Membership, MembershipCreate, MembershipUpdate
]

type MakeAccount = Callable[..., Awaitable[Account]]
type CountRows = Callable[[], Awaitable[int]]
type ReadEmails = Callable[[], Awaitable[set[str]]]
type ErrorHandler = Callable[..., Awaitable[JSONResponse]]
