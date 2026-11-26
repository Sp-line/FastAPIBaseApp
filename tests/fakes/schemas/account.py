from pydantic import BaseModel


class AccountCreate(BaseModel):
    email: str
    balance: int = 0
    nickname: str | None = None


class AccountUpdate(BaseModel):
    email: str | None = None
    balance: int | None = None
    nickname: str | None = None
