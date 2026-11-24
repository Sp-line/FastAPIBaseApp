from typing import TYPE_CHECKING

from app.exceptions.handlers.db import register_db_exception_handlers

if TYPE_CHECKING:
    from fastapi import FastAPI


def register_exception_handlers(app: FastAPI) -> None:
    register_db_exception_handlers(app)
