from fastapi import FastAPI

from app.exceptions.db import ObjectNotFoundError
from app.exceptions.handlers import register_exception_handlers
from app.exceptions.handlers.db import object_not_found_handler


def test_register_exception_handlers__app_given__registers_db_handlers() -> None:
    app = FastAPI()

    register_exception_handlers(app)

    assert app.exception_handlers[ObjectNotFoundError] is object_not_found_handler
