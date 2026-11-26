from typing import TYPE_CHECKING

import pytest

from app.repositories.base import CommandRepository
from app.repositories.base import QueryRepository
from app.repositories.handlers.base import TableErrorHandler
from tests.fakes.error_mappings import FAKE_ERROR_MAPPINGS
from tests.fakes.models import Account
from tests.fakes.models import Membership
from tests.fakes.models import Widget
from tests.fakes.repositories import FakeEntityRepository

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from tests.typedefs import AccountRepository
    from tests.typedefs import CountRows
    from tests.typedefs import MembershipRepository
    from tests.typedefs import ReadEmails
    from tests.typedefs import WidgetQueryRepository


@pytest.fixture
def widget_repository(db_session: AsyncSession) -> WidgetQueryRepository:
    return QueryRepository(Widget, db_session)


@pytest.fixture
def account_repository(db_session: AsyncSession) -> AccountRepository:
    return CommandRepository(
        Account,
        db_session,
        TableErrorHandler(*FAKE_ERROR_MAPPINGS),
    )


@pytest.fixture
def membership_repository(db_session: AsyncSession) -> MembershipRepository:
    return CommandRepository(
        Membership,
        db_session,
        TableErrorHandler(*FAKE_ERROR_MAPPINGS),
    )


@pytest.fixture
def entity_repository(db_session: AsyncSession) -> FakeEntityRepository:
    return FakeEntityRepository(db_session)


@pytest.fixture
def accounts_count(db_session: AsyncSession) -> CountRows:
    return QueryRepository(Account, db_session).count


@pytest.fixture
def account_emails(db_session: AsyncSession) -> ReadEmails:
    repository = QueryRepository(Account, db_session)

    async def read() -> set[str]:
        db_session.expire_all()
        return {row.email for row in await repository.get_all()}

    return read
