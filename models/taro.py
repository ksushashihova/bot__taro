import random
from sqlalchemy import Integer, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from settings.database import Base, connection


class TaroCard(Base):
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type: Mapped[str] 
    name: Mapped[str]
    meaning: Mapped[str]
    desc: Mapped[str]
    photo: Mapped[str]

    @classmethod
    @connection
    async def add(
        cls,
        type: str,
        name: str,
        meaning: str,
        desc: str,
        photo: str,
        session: AsyncSession = None,
    ):
        new_card = TaroCard(
            type=type, name=name, meaning=meaning, desc=desc, photo=photo
        )

        session.add(new_card)
        await session.commit()
        print(f"Создана карта с ID {new_card.id}")

    @classmethod
    @connection
    async def get_by_id(
        cls, id: int, session: AsyncSession = None
    ):  # в бейзе один сделать
        rows = await session.execute(select(cls).where(cls.id == id))
        obj = rows.scalars().first()
        return obj

    @classmethod
    @connection
    async def get_by_idd(cls, user_id: int, session: AsyncSession = None):
        rows = await session.execute(select(cls).where(cls.user_id == user_id))
        obj = rows.scalars().first()
        return obj.id

    @connection
    async def generate_tarot_message(session: AsyncSession) -> tuple[str, str | None]:
        result = await session.execute(select(TaroCard))
        tarot_cards = result.scalars().all()

        if not tarot_cards:
            # возвращаем и текст, и None вместо фото
            return "В базе данных нет карт Таро.", None

        selected_card = random.choice(tarot_cards)
        message = f"Ты вытянул карту: **{selected_card.name}**\nЗначение: {selected_card.meaning}"
        card_photo = selected_card.photo  # имя файла

        return message, card_photo

    def __repr__(self):
        return f"[{self.id}]|{self.user_id}] {self.user_name} | {self.limit}"
