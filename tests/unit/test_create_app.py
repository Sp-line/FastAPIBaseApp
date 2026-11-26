from fastapi import FastAPI

from app.exceptions.handlers import register_exception_handlers


def test_create__default_app__registers_all_exception_handlers(
    created_app: FastAPI,
) -> None:
    reference = FastAPI()
    register_exception_handlers(reference)

    assert created_app.exception_handlers == reference.exception_handlers
