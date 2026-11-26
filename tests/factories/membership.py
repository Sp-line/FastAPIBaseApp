from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory

from tests.fakes.models import Membership


class MembershipFactory(SQLAlchemyFactory[Membership]):
    __set_primary_key__ = False
    __set_foreign_keys__ = False
    __random_seed__ = 1234
