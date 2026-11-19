from enum import StrEnum
from enum import auto


class DBDriver(StrEnum):
    ASYNCPG = auto()
    PSYCOPG = auto()


class URLScheme(StrEnum):
    HTTP = auto()
    HTTPS = auto()
