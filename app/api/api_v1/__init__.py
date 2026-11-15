from fastapi import APIRouter

from app.api.api_v1.system import router as system_router
from app.core.config import settings

router = APIRouter(
    prefix=settings.api.v1.prefix,
)

router.include_router(system_router, tags=["System"])
