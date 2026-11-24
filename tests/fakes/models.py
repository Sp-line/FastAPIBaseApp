from sqlalchemy import CheckConstraint
from sqlalchemy import ForeignKey
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import INT4RANGE
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.dialects.postgresql import Range
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.core.models.base import Base
from app.core.models.mixins import IntIdPkMixin


class Widget(IntIdPkMixin, Base):
    name: Mapped[str] = mapped_column()


class Account(IntIdPkMixin, Base):
    __table_args__ = (CheckConstraint("balance >= 0", name="non_negative_balance"),)

    email: Mapped[str] = mapped_column(unique=True)
    balance: Mapped[int] = mapped_column(default=0)


class Membership(IntIdPkMixin, Base):
    __table_args__ = (
        UniqueConstraint("account_id", "team", name="uq_memberships_team"),
    )

    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    team: Mapped[str] = mapped_column()


class Invoice(IntIdPkMixin, Base):
    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"),
    )


class Booking(IntIdPkMixin, Base):
    __table_args__ = (
        ExcludeConstraint(("period", "&&"), using="gist", name="ex_bookings_period"),
    )

    period: Mapped[Range[int]] = mapped_column(INT4RANGE)
