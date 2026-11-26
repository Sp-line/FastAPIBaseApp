from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.core.models.base import Base
from app.core.models.mixins import IntIdPkMixin


class Widget(IntIdPkMixin, Base):
    name: Mapped[str] = mapped_column()
