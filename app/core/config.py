from enum import StrEnum
from enum import auto
from typing import Literal

from pydantic import BaseModel
from pydantic import HttpUrl
from pydantic import PostgresDsn
from pydantic import SecretStr
from pydantic import computed_field
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class RunConfig(BaseModel):
    scheme: Literal["http", "https"] = "http"
    host: str = "0.0.0.0"  # noqa: S104
    port: int = 8000

    @property
    def base_url(self) -> str:
        return f"{self.scheme}://{self.host}:{self.port}"


class ApiV1Prefix(BaseModel):
    prefix: str = "/v1"


class ApiPrefix(BaseModel):
    prefix: str = "/api"
    v1: ApiV1Prefix = ApiV1Prefix()

    @property
    def full_prefix(self) -> str:
        return f"{self.prefix}{self.v1.prefix}"


class DBDriver(StrEnum):
    ASYNCPG = auto()
    PSYCOPG = auto()


class TestDBConfig(BaseModel):
    image: str = "postgres:15-alpine"
    driver: DBDriver = DBDriver.ASYNCPG


class TestAPIConfig(BaseModel):
    base_url: HttpUrl = HttpUrl("http://test")


class DatabaseConfig(BaseModel):
    host: str
    port: int = 5432
    name: str
    user: str
    password: SecretStr

    echo: bool = False
    echo_pool: bool = False
    pool_size: int = 50
    max_overflow: int = 10

    naming_convention: dict[str, str] = {
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }

    @computed_field
    def url(self) -> PostgresDsn:
        user = self.user
        password = self.password.get_secret_value()
        host = self.host
        port = self.port
        name = self.name

        return PostgresDsn(
            f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{name}",
        )


class Settings(BaseSettings):
    run: RunConfig = RunConfig()
    api: ApiPrefix = ApiPrefix()
    test_db: TestDBConfig = TestDBConfig()
    test_api: TestAPIConfig = TestAPIConfig()
    db: DatabaseConfig

    model_config = SettingsConfigDict(
        env_file=(".env.template", ".env"),
        case_sensitive=False,
        env_nested_delimiter="__",
        env_prefix="APP_CONFIG__",
        extra="ignore",
    )

    @property
    def api_v1_url(self) -> str:
        return f"{self.run.base_url}{self.api.full_prefix}"


settings = Settings()
