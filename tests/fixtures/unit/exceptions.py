from unittest.mock import MagicMock

import pytest
from fastapi import Request


@pytest.fixture
def request_stub() -> MagicMock:
    return MagicMock(spec=Request)
