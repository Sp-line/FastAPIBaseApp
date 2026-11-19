from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from httpx import ASGITransport
from httpx import AsyncClient

from app.core.config import settings
from app.main import app

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from dishka import AsyncContainer
    from fastapi import FastAPI


@pytest.fixture
def test_app(dishka_container: AsyncContainer) -> FastAPI:
    app.state.dishka_container = dishka_container
    return app


@pytest.fixture
async def async_client(test_app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=test_app)

    async with AsyncClient(
        transport=transport,
        base_url=settings.api_v1_url,
    ) as client:
        yield client
