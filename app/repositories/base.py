from typing import TYPE_CHECKING

from pydantic import BaseModel
from sqlalchemy import delete
from sqlalchemy import exists
from sqlalchemy import func
from sqlalchemy import insert
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: TC002

from app.repositories.dto import CursorPage

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from collections.abc import Iterable
    from collections.abc import Mapping
    from collections.abc import Sequence

    from app.core.models.mixins import IntIdPkMixin
    from app.repositories.handlers.base import TableErrorHandler

type NonEmptyFields = tuple[str, *tuple[str, ...]]
type Created = bool


class QueryRepository[TModel: IntIdPkMixin]:
    def __init__(self, model: type[TModel], session: AsyncSession) -> None:
        self._model = model
        self._session = session

    async def get_by_id(
        self,
        obj_id: int,
        *,
        for_update: bool = False,
    ) -> TModel | None:
        return await self._session.get(
            self._model,
            obj_id,
            with_for_update=for_update,
        )

    async def get_all(self, skip: int = 0, limit: int = 100) -> Sequence[TModel]:
        stmt = select(self._model).order_by(self._model.id).offset(skip).limit(limit)
        result = await self._session.scalars(stmt)
        return result.all()

    async def get_by_ids(self, obj_ids: Iterable[int]) -> Sequence[TModel]:
        unique_ids = set(obj_ids)
        if not unique_ids:
            return []

        stmt = (
            select(self._model)
            .where(self._model.id.in_(unique_ids))
            .order_by(self._model.id)
        )
        result = await self._session.scalars(stmt)
        return result.all()

    async def stream_all(self, batch_size: int = 1000) -> AsyncIterator[TModel]:
        stmt = (
            select(self._model)
            .order_by(self._model.id)
            .execution_options(yield_per=batch_size)
        )
        stream = await self._session.stream_scalars(stmt)

        try:
            async for item in stream:
                yield item
        finally:
            await stream.close()

    async def get_page_by_cursor(
        self,
        cursor: int | None = None,
        limit: int = 100,
    ) -> CursorPage[TModel]:
        stmt = select(self._model).order_by(self._model.id).limit(limit + 1)
        if cursor is not None:
            stmt = stmt.where(self._model.id > cursor)

        result = await self._session.scalars(stmt)
        objs = result.all()

        items = objs[:limit]
        has_more = len(objs) > limit
        next_cursor = items[-1].id if has_more and items else None

        return CursorPage(items=items, next_cursor=next_cursor)

    async def exists(self, obj_id: int) -> bool:
        stmt = select(exists().where(self._model.id == obj_id))
        result = await self._session.scalar(stmt)
        return bool(result)

    async def count(self) -> int:
        stmt = select(func.count(self._model.id))
        result = await self._session.scalar(stmt)
        return result or 0


class CommandRepository[
    TModel: IntIdPkMixin,
    TCreateSchema: BaseModel,
    TUpdateSchema: BaseModel,
]:
    def __init__(
        self,
        model: type[TModel],
        session: AsyncSession,
        table_error_handler: TableErrorHandler,
    ) -> None:
        self._model = model
        self._session = session
        self._table_error_handler = table_error_handler

    async def create(self, data: TCreateSchema) -> TModel:
        stmt = insert(self._model).values(**data.model_dump()).returning(self._model)

        try:
            result = await self._session.execute(stmt)
        except IntegrityError as e:
            self._table_error_handler.handle(e)

        return result.scalar_one()

    async def update(self, obj_id: int, data: TUpdateSchema) -> TModel | None:
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            return await self._session.get(self._model, obj_id)

        stmt = (
            update(self._model)
            .where(self._model.id == obj_id)
            .values(**update_data)
            .returning(self._model)
            .execution_options(populate_existing=True)
        )

        try:
            result = await self._session.execute(stmt)
        except IntegrityError as e:
            self._table_error_handler.handle(e)

        return result.scalar_one_or_none()

    async def delete(self, obj_id: int) -> int | None:
        stmt = (
            delete(self._model).where(self._model.id == obj_id).returning(self._model.id)
        )

        try:
            result = await self._session.execute(stmt)
        except IntegrityError as e:
            self._table_error_handler.handle(e)

        return result.scalar_one_or_none()

    async def bulk_create(
        self,
        data: Iterable[TCreateSchema],
        *,
        sort_by_parameter_order: bool = False,
    ) -> Sequence[TModel]:
        insert_data = [item.model_dump() for item in data]
        if not insert_data:
            return []

        stmt = insert(self._model).returning(
            self._model, sort_by_parameter_order=sort_by_parameter_order
        )

        try:
            result = await self._session.scalars(stmt, insert_data)
        except IntegrityError as e:
            self._table_error_handler.handle(e)

        return result.all()

    async def bulk_update(self, data: Mapping[int, TUpdateSchema]) -> Sequence[TModel]:
        if not data:
            return []

        update_data: list[dict[str, object]] = []
        update_ids: list[int] = []

        for obj_id, schema in data.items():
            data_dict = schema.model_dump(exclude_unset=True)
            if data_dict:
                data_dict["id"] = obj_id
                update_data.append(data_dict)
                update_ids.append(obj_id)

        if not update_data:
            return []

        update_data.sort(key=lambda item: (tuple(sorted(item)), item["id"]))
        stmt = update(self._model)

        try:
            await self._session.execute(stmt, update_data)
        except IntegrityError as e:
            self._table_error_handler.handle(e)

        select_stmt = (
            select(self._model)
            .where(self._model.id.in_(update_ids))
            .order_by(self._model.id)
            .execution_options(populate_existing=True)
        )

        result = await self._session.scalars(select_stmt)

        return result.all()

    async def bulk_delete(self, obj_ids: Iterable[int]) -> Sequence[int]:
        unique_ids = set(obj_ids)
        if not unique_ids:
            return []

        stmt = (
            delete(self._model)
            .where(self._model.id.in_(unique_ids))
            .returning(self._model.id)
        )

        try:
            result = await self._session.scalars(stmt)
        except IntegrityError as e:
            self._table_error_handler.handle(e)

        return result.all()

    async def upsert(
        self,
        data: TCreateSchema,
        *,
        conflict_fields: NonEmptyFields,
        update_fields: NonEmptyFields | None = None,
    ) -> TModel:
        upsert_data = data.model_dump()

        fields_to_update = self._resolve_update_fields(
            upsert_data,
            conflict_fields,
            update_fields,
        )

        insert_stmt = pg_insert(self._model).values(**upsert_data)
        stmt = (
            insert_stmt.on_conflict_do_update(
                index_elements=conflict_fields,
                set_={field: insert_stmt.excluded[field] for field in fields_to_update},
            )
            .returning(self._model)
            .execution_options(populate_existing=True)
        )

        try:
            result = await self._session.execute(stmt)
        except IntegrityError as e:
            self._table_error_handler.handle(e)

        return result.scalar_one()

    async def bulk_upsert(
        self,
        data: Iterable[TCreateSchema],
        *,
        conflict_fields: NonEmptyFields,
        update_fields: NonEmptyFields | None = None,
    ) -> Sequence[TModel]:
        insert_data = [item.model_dump() for item in data]
        if not insert_data:
            return []

        fields_to_update = self._resolve_update_fields(
            insert_data[0],
            conflict_fields,
            update_fields,
        )

        insert_stmt = pg_insert(self._model).values(insert_data)
        stmt = (
            insert_stmt.on_conflict_do_update(
                index_elements=conflict_fields,
                set_={field: insert_stmt.excluded[field] for field in fields_to_update},
            )
            .returning(self._model)
            .execution_options(populate_existing=True)
        )

        try:
            result = await self._session.scalars(stmt)
        except IntegrityError as e:
            self._table_error_handler.handle(e)

        return result.all()

    async def get_or_create(
        self,
        data: TCreateSchema,
        *,
        conflict_fields: NonEmptyFields,
    ) -> tuple[TModel, Created]:
        create_data = data.model_dump()
        conflict_data = {field: create_data[field] for field in conflict_fields}

        insert_stmt = (
            pg_insert(self._model)
            .values(**create_data)
            .on_conflict_do_nothing(index_elements=conflict_fields)
            .returning(self._model)
        )

        try:
            result = await self._session.execute(insert_stmt)
        except IntegrityError as e:
            self._table_error_handler.handle(e)

        if (obj := result.scalar_one_or_none()) is not None:
            return obj, True

        select_stmt = (
            select(self._model)
            .filter_by(**conflict_data)
            .execution_options(populate_existing=True)
        )
        existing_result = await self._session.execute(select_stmt)
        return existing_result.scalar_one(), False

    @staticmethod
    def _resolve_update_fields(
        all_fields: Iterable[str],
        conflict_fields: NonEmptyFields,
        update_fields: NonEmptyFields | None,
    ) -> tuple[str, ...]:
        if update_fields is not None:
            return update_fields
        conflict_set = set(conflict_fields)
        return tuple(field for field in all_fields if field not in conflict_set)
