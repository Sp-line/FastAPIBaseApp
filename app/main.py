from granian import Granian
from granian.constants import Interfaces

from app.api import router
from app.core.config import settings
from app.create_app import create

app = create()
app.include_router(router)

if __name__ == "__main__":
    Granian(
        "app.main:app",
        address=settings.run.host,
        port=settings.run.port,
        interface=Interfaces.ASGI,
        reload=True,
    ).serve()
