from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory

from tests.fakes.models import Widget


class WidgetFactory(SQLAlchemyFactory[Widget]):
    __set_primary_key__ = False
    __random_seed__ = 1234


def build_widgets(*obj_ids: int) -> list[Widget]:
    return [WidgetFactory.build(id=obj_id) for obj_id in obj_ids]
