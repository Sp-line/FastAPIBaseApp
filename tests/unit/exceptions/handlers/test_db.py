import json
import logging
from collections.abc import Awaitable
from collections.abc import Callable
from typing import cast
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi import Request
from fastapi import status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.constants.messages.db import DBErrorMessage
from app.exceptions.db import CheckError
from app.exceptions.db import DeleteError
from app.exceptions.db import ExclusionError
from app.exceptions.db import ObjectNotFoundError
from app.exceptions.db import RelatedObjectNotFoundError
from app.exceptions.db import UniqueError
from app.exceptions.db import UniqueFieldError
from app.exceptions.handlers import db as handlers
from tests.factories.integrity_error import build_integrity_error

type Handler = Callable[..., Awaitable[JSONResponse]]


@pytest.fixture
def request_stub() -> MagicMock:
    return MagicMock(spec=Request)


def body_of(response: JSONResponse) -> dict[str, str]:
    return cast("dict[str, str]", json.loads(bytes(response.body)))


@pytest.mark.parametrize(
    ("handler", "error", "expected_status", "expected_detail"),
    [
        (
            handlers.object_not_found_handler,
            ObjectNotFoundError("widgets", obj_id=1),
            status.HTTP_404_NOT_FOUND,
            "Requested resource not found.",
        ),
        (
            handlers.unique_field_handler,
            UniqueFieldError("accounts", "email"),
            status.HTTP_409_CONFLICT,
            "Resource with this email already exists.",
        ),
        (
            handlers.unique_handler,
            UniqueError("memberships", ("account_id", "team")),
            status.HTTP_409_CONFLICT,
            "Resource with these fields already exists: account_id, team.",
        ),
        (
            handlers.related_object_not_found_handler,
            RelatedObjectNotFoundError("memberships", "account_id"),
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Related resource for field 'account_id' not found.",
        ),
        (
            handlers.delete_handler,
            DeleteError("accounts", "invoices"),
            status.HTTP_409_CONFLICT,
            DBErrorMessage.DELETE_CONSTRAINT,
        ),
        (
            handlers.exclusion_handler,
            ExclusionError("bookings", ("period",)),
            status.HTTP_409_CONFLICT,
            DBErrorMessage.EXCLUSION_CONSTRAINT,
        ),
        (
            handlers.check_handler,
            CheckError("accounts", "balance >= 0"),
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            DBErrorMessage.CHECK_CONSTRAINT,
        ),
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
async def test_db_handlers__db_error__returns_mapped_status_and_detail(
    request_stub: MagicMock,
    handler: Handler,
    error: Exception,
    expected_status: int,
    expected_detail: str,
) -> None:
    response = await handler(request_stub, error)

    assert response.status_code == expected_status
    assert body_of(response) == {"detail": expected_detail}


@pytest.mark.parametrize(
    ("handler", "error"),
    [
        (handlers.object_not_found_handler, ObjectNotFoundError("secret_table", 1)),
        (handlers.delete_handler, DeleteError("secret_table", "secret_ref")),
        (handlers.exclusion_handler, ExclusionError("secret_table", ("secret_col",))),
        (handlers.check_handler, CheckError("secret_table", "secret_col > 0")),
    ],
    ids=["object_not_found", "delete", "exclusion", "check"],
)
async def test_db_handlers__error_with_internal_names__does_not_leak_them(
    request_stub: MagicMock,
    handler: Handler,
    error: Exception,
) -> None:
    response = await handler(request_stub, error)

    assert b"secret" not in bytes(response.body)


async def test_integrity_handler__integrity_error__returns_generic_500(
    request_stub: MagicMock,
) -> None:
    error = build_integrity_error()

    response = await handlers.integrity_handler(request_stub, error)

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert body_of(response) == {"detail": DBErrorMessage.INTEGRITY_ERROR}


async def test_integrity_handler__integrity_error__logs_error_with_exception_info(
    request_stub: MagicMock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    error = build_integrity_error()

    with caplog.at_level(logging.ERROR, logger=handlers.logger.name):
        await handlers.integrity_handler(request_stub, error)

    record = caplog.records[-1]
    assert record.levelno == logging.ERROR
    assert record.exc_info is not None
    assert record.exc_info[1] is error


async def test_integrity_handler__integrity_error__does_not_leak_sql_details(
    request_stub: MagicMock,
) -> None:
    error = IntegrityError("INSERT INTO secret_table", {"pw": "secret"}, Exception())

    response = await handlers.integrity_handler(request_stub, error)

    assert b"secret" not in bytes(response.body)


@pytest.mark.parametrize(
    ("error_type", "handler"),
    [
        (ObjectNotFoundError, handlers.object_not_found_handler),
        (UniqueFieldError, handlers.unique_field_handler),
        (UniqueError, handlers.unique_handler),
        (RelatedObjectNotFoundError, handlers.related_object_not_found_handler),
        (DeleteError, handlers.delete_handler),
        (ExclusionError, handlers.exclusion_handler),
        (CheckError, handlers.check_handler),
        (IntegrityError, handlers.integrity_handler),
    ],
    ids=[
        "object_not_found",
        "unique_field",
        "unique",
        "related_object_not_found",
        "delete",
        "exclusion",
        "check",
        "integrity",
    ],
)
def test_register_db_exception_handlers__app_given__registers_handler_per_error_type(
    error_type: type[Exception],
    handler: Handler,
) -> None:
    app = FastAPI()

    handlers.register_db_exception_handlers(app)

    assert app.exception_handlers[error_type] is handler
