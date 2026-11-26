from polyfactory import Use
from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory

from tests.fakes.models import Account


class AccountFactory(SQLAlchemyFactory[Account]):
    __set_primary_key__ = False
    __random_seed__ = 1234

    balance = Use(lambda: 0)
