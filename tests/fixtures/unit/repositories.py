from typing import TYPE_CHECKING
from unittest.mock import AsyncMock
from unittest.mock import MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants.db import PostgresErrorCode
from app.exceptions.db import CheckError
from app.exceptions.db import UniqueFieldError
from app.repositories.base import CommandRepository
from app.repositories.base import QueryRepository
from app.repositories.handlers.base import TableErrorHandler
from app.repositories.handlers.dto import ConstraintMapping
from tests.factories.constraint_mapping import build_unique_mapping
from tests.fakes.models import Account
from tests.fakes.models import Widget

if TYPE_CHECKING:
    from tests.typedefs import AccountRepository
    from tests.typedefs import WidgetQueryRepository


@pytest.fixture
def mocked_session() -> AsyncMock:
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def mocked_table_error_handler() -> MagicMock:
    handler = MagicMock(spec=TableErrorHandler)
    handler.handle.side_effect = UniqueFieldError("accounts", "email")
    return handler


@pytest.fixture
def table_error_handler() -> TableErrorHandler:
    return TableErrorHandler(
        build_unique_mapping(),
        ConstraintMapping(
            PostgresErrorCode.CHECK_VIOLATION,
            "ck_widgets_positive",
            lambda: CheckError("widgets", "id > 0"),
        ),
    )


@pytest.fixture
def query_repository(mocked_session: AsyncMock) -> WidgetQueryRepository:
    return QueryRepository(Widget, mocked_session)


@pytest.fixture
def command_repository(
    mocked_session: AsyncMock,
    mocked_table_error_handler: MagicMock,
) -> AccountRepository:
    return CommandRepository(Account, mocked_session, mocked_table_error_handler)
