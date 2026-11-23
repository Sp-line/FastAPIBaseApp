from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory

from tests.fakes.models import Widget


class WidgetFactory(SQLAlchemyFactory[Widget]):
    __set_primary_key__ = False
    __random_seed__ = 1234
