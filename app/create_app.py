from dishka import make_async_container
from dishka.integrations.fastapi import setup_dishka as setup_fastapi_dishka
from fastapi import FastAPI

from app.dependencies import InfrastructureProvider
from app.exceptions.handlers import register_exception_handlers


def create() -> FastAPI:
    app = FastAPI()

    container = make_async_container(
        InfrastructureProvider(),
    )

    setup_fastapi_dishka(container, app)
    register_exception_handlers(app)

    return app
