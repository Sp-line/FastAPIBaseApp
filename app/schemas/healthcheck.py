from typing import Literal

from pydantic import BaseModel


class HealthCheckRes(BaseModel):
    status: Literal["healthy"] = "healthy"
