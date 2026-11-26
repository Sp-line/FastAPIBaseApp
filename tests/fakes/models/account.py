from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.core.models.base import Base
from app.core.models.mixins import IntIdPkMixin


class Account(IntIdPkMixin, Base):
    __table_args__ = (CheckConstraint("balance >= 0", name="non_negative_balance"),)

    email: Mapped[str] = mapped_column(unique=True)
    balance: Mapped[int] = mapped_column(default=0)
    nickname: Mapped[str | None] = mapped_column(default=None)
