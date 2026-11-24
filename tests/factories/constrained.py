from polyfactory import Use
from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory
from sqlalchemy.dialects.postgresql import Range

from tests.fakes.models import Account
from tests.fakes.models import Booking
from tests.fakes.models import Invoice
from tests.fakes.models import Membership


class AccountFactory(SQLAlchemyFactory[Account]):
    __set_primary_key__ = False
    __random_seed__ = 1234

    balance = Use(lambda: 0)


class MembershipFactory(SQLAlchemyFactory[Membership]):
    __set_primary_key__ = False
    __set_foreign_keys__ = False
    __random_seed__ = 1234


class InvoiceFactory(SQLAlchemyFactory[Invoice]):
    __set_primary_key__ = False
    __set_foreign_keys__ = False
    __random_seed__ = 1234


BOOKING_LOWER = 1
BOOKING_UPPER = 10


class BookingFactory(SQLAlchemyFactory[Booking]):
    __set_primary_key__ = False
    __random_seed__ = 1234

    period = Use(lambda: Range(BOOKING_LOWER, BOOKING_UPPER))
