from typing import TYPE_CHECKING

import pytest

from app.exceptions.db import UniqueFieldError
from tests.factories.integrity_error import build_integrity_error
from tests.fakes.schemas import AccountCreate
from tests.fakes.schemas import AccountUpdate

if TYPE_CHECKING:
    from collections.abc import Awaitable
    from collections.abc import Callable
    from unittest.mock import AsyncMock
    from unittest.mock import MagicMock

    from tests.typedefs import AccountRepository


@pytest.mark.parametrize(
    "operation",
    [
        lambda repo: repo.create(AccountCreate(email="a@x")),
        lambda repo: repo.update(1, AccountUpdate(balance=1)),
        lambda repo: repo.delete(1),
        lambda repo: repo.bulk_create([AccountCreate(email="a@x")]),
        lambda repo: repo.bulk_update({1: AccountUpdate(balance=1)}),
        lambda repo: repo.bulk_delete([1]),
        lambda repo: repo.upsert(AccountCreate(email="a@x"), conflict_fields=("email",)),
        lambda repo: repo.bulk_upsert(
            [AccountCreate(email="a@x")],
            conflict_fields=("email",),
        ),
        lambda repo: repo.get_or_create(
            AccountCreate(email="a@x"),
            conflict_fields=("email",),
        ),
    ],
    ids=[
        "create",
        "update",
        "delete",
        "bulk_create",
        "bulk_update",
        "bulk_delete",
        "upsert",
        "bulk_upsert",
        "get_or_create",
    ],
)
async def test_write_operations__integrity_error__delegates_to_table_error_handler(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
    mocked_table_error_handler: MagicMock,
    operation: Callable[[AccountRepository], Awaitable[object]],
) -> None:
    error = build_integrity_error()
    mocked_session.execute.side_effect = error
    mocked_session.scalars.side_effect = error

    with pytest.raises(UniqueFieldError):
        await operation(command_repository)

    mocked_table_error_handler.handle.assert_called_once_with(error)


async def test_write_operations__non_integrity_error__propagates_unhandled(
    command_repository: AccountRepository,
    mocked_session: AsyncMock,
    mocked_table_error_handler: MagicMock,
) -> None:
    mocked_session.execute.side_effect = ConnectionError("db down")

    with pytest.raises(ConnectionError):
        await command_repository.create(AccountCreate(email="a@x"))

    mocked_table_error_handler.handle.assert_not_called()
