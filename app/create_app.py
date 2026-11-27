from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from dishka import make_async_container
from dishka.integrations.fastapi import setup_dishka as setup_fastapi_dishka
from fastapi import FastAPI

from app.dependencies import InfrastructureProvider
from app.exceptions.handlers import register_exception_handlers

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await app.state.dishka_container.close()


def create() -> FastAPI:
    app = FastAPI(lifespan=lifespan)

    container = make_async_container(
        InfrastructureProvider(),
    )

    setup_fastapi_dishka(container, app)
    register_exception_handlers(app)

    return app
