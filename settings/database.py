from datetime import datetime
from typing import Annotated, List, Self

from sqlalchemy import String, func, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import (
    AsyncAttrs,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    class_mapper,
    declared_attr,
    mapped_column,
)

from settings.config import settings

DATABASE_URL = settings.get_async_db_url()

engine = create_async_engine(url=DATABASE_URL)
session_maker = async_sessionmaker(engine, expire_on_commit=False)


def connection(method):
    async def wrapper(*args, **kwargs):
        async with session_maker() as session:
            try:
                return await method(*args, session=session, **kwargs)
            except Exception as e:
                await session.rollback()
                raise e
            finally:
                await session.close()

    return wrapper


class Base(DeclarativeBase, AsyncAttrs):
    __abstract__ = True

   
    create_at: Mapped[datetime] = mapped_column(default=func.now())

    @declared_attr.directive
    def __tablename__(cls) -> str:
        return cls.__name__.lower() + "s"

    @classmethod
    @connection
    async def get(cls, **creterias) -> None | Self:
        session = creterias.pop('session')
        query = select(cls).filter_by(**creterias)
        rows = await session.execute(query)
        return rows.scalar_one_or_none()

    @classmethod
    @connection
    async def get_all_by_creterias(
        cls, session: AsyncSession = None, **creterias
    ) -> list[Self]:
        query = select(cls).filter_by(**creterias)
        rows = await session.execute(query)
        return rows.scalars().all()

    @classmethod
    @connection
    async def get_all(cls, session: AsyncSession = None) -> list[Self]:
        query = select(cls)
        rows = await session.execute(query)
        return rows.scalars().all()

    @classmethod
    @connection
    async def create(cls, session: AsyncSession = None, **data) -> Self:
        new_row = cls(**data)
        session.add(new_row)
        await session.commit()
        return new_row

    @classmethod
    @connection
    async def create_many(
        cls, datas: list[dict], session: AsyncSession = None
    ) -> list[Self]:
        new_rows = [cls(**data) for data in datas]
        session.add_all(new_rows)
        await session.commit()
        return new_rows

    @classmethod
    @connection
    async def update(cls, id: int, session: AsyncSession = None, **data) -> Self:
        query = select(cls).where(cls.user_id == id)
        rows = await session.execute(query)
        concrete_row = rows.scalar_one_or_none()

        if not concrete_row:
            raise ValueError(
                f"Данные с таким id в таблице {cls.__tablename__} не найдены"
            )

        for key, value in data.items():
            if key not in concrete_row.__dict__:
                raise ValueError(f'Колонки "{key}" нету в таблице {cls.__tablename__}')
            if getattr(concrete_row, key) != value:
                setattr(concrete_row, key, value)

        await session.commit()
        return concrete_row

    @classmethod
    @connection
    async def delete(cls, id: int, session: AsyncSession = None) -> bool:
        query = select(cls).where(cls.id == id)
        rows = await session.execute(query)
        row = rows.unique().scalar_one_or_none()

        if row:
            await session.delete(row)
            await session.commit()
            return True
        return False

    def to_dict(self) -> dict:
        columns = class_mapper(self.__class__).columns
        return {column.key: getattr(self, column.key) for column in columns}


# Типы с аннотациями
uniq_str_an = Annotated[str, mapped_column(unique=True)]
array_or_none_an = Annotated[List[str], mapped_column(ARRAY(String), default=[])]

# class Base(DeclarativeBase):
#     __abstract__ = True

#     id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
#     create_at: Mapped[datetime] = mapped_column(default=func.now())

#     @declared_attr.directive
#     def __tablename__(cls) -> str:
#         return cls.__name__.lower() + "s"

#     @classmethod
#     @connection
#     async def add(cls, session: AsyncSession = None, **values) -> Self:
#         new_instance = cls(**values)
#         session.add(new_instance)
#         try:
#             await session.commit()
#         except Exception as e:
#             await session.rollback()
#             raise e
#         return new_instance

#     @classmethod
#     @connection
#     async def get(cls,
#             session: AsyncSession = None,
#             **creteria) -> Self:
#         query = select(cls).filter_by(**creteria)
#         rows = await session.execute(query)
#         return rows.scalar_one_or_none()


#     @classmethod
#     @connection
#     async def delete_per_id(cls, id: int, session: AsyncSession = None):
#         rows = await session.execute(select(cls).where(cls.id == id))
#         concrete_row = rows.scalars().first()
#         if not concrete_row:
#             return False

#         session.delete(concrete_row)
#         await session.commit()
#         return True

#     @classmethod
#     @connection
#     async def get_by_id(cls, id: int, session: Session = None):
#         rows = await session.execute(select(cls).where(cls.id == id))
#         obj = rows.scalars().first()
#         return obj

#     @classmethod
#     @connection
#     async def get_all(cls, session: Session = None) -> list[User]:
#         rows = await session.execute(select(cls))
#         objs = rows.scalars().all()
#         return objs

#     def to_dict(self) -> dict:
#         columns = class_mapper(self.__class__).columns
#         return {column.key: getattr(self, column.key) for column in columns}

#     @classmethod
#     @connection
#     async def update_per_id(cls,
#                     user_id: int,
#                     session: AsyncSession = None,
#                     **instance: Dict[str, Any]):

#         rows = await session.execute(select(cls).where(cls.user_id == user_id))
#         concrete_row = rows.scalars().first()

#         if not concrete_row:
#             return None

#         changed = False
#         for key, value in instance.items():
#             if getattr(concrete_row, key) != value:
#                 setattr(concrete_row, key, value)
#                 changed = True

#         if changed:
#             await session.commit()

#         return concrete_row
