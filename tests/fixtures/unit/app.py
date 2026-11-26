from typing import TYPE_CHECKING

import pytest

from app.create_app import create

if TYPE_CHECKING:
    from fastapi import FastAPI


@pytest.fixture
def created_app() -> FastAPI:
    return create()
