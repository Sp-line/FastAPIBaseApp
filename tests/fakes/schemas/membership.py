from pydantic import BaseModel


class MembershipCreate(BaseModel):
    account_id: int
    team: str


class MembershipUpdate(BaseModel):
    account_id: int | None = None
    team: str | None = None
