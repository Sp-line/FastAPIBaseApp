from fastapi import APIRouter

from app.schemas.healthcheck import HealthCheckRes

router = APIRouter()


@router.get("/health")
async def health_check() -> HealthCheckRes:
    return HealthCheckRes()
