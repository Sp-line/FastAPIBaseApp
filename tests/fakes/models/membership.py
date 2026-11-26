from sqlalchemy import ForeignKey
from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.core.models.base import Base
from app.core.models.mixins import IntIdPkMixin


class Membership(IntIdPkMixin, Base):
    __table_args__ = (
        UniqueConstraint("account_id", "team", name="uq_memberships_team"),
    )

    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    team: Mapped[str] = mapped_column()
