from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi import Request
from httpx import ASGITransport
from httpx import AsyncClient

from app.exceptions.handlers import register_exception_handlers

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


@pytest.fixture
def error_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/raise")
    async def raise_error(request: Request) -> None:
        raise request.app.state.error

    return app


@pytest.fixture
async def error_client(error_app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=error_app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
