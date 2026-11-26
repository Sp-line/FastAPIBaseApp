import json
from typing import TYPE_CHECKING
from typing import cast

if TYPE_CHECKING:
    from fastapi.responses import JSONResponse


def body_of(response: JSONResponse) -> dict[str, str]:
    return cast("dict[str, str]", json.loads(bytes(response.body)))
