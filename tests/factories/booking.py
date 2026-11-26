from polyfactory import Use
from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory
from sqlalchemy.dialects.postgresql import Range

from tests.constants import BOOKING_LOWER
from tests.constants import BOOKING_UPPER
from tests.fakes.models import Booking


class BookingFactory(SQLAlchemyFactory[Booking]):
    __set_primary_key__ = False
    __random_seed__ = 1234

    period = Use(lambda: Range(BOOKING_LOWER, BOOKING_UPPER))
