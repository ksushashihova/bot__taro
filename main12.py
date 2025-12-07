import asyncio
from aiogram import Bot
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.redis import RedisStorage

TG_TOKEN = "твой_токен"

async def main():
    bot = Bot(token='7862493489:AAHpGBbwzPN7xARJy1om4gwOqb6CVlN6G6s')
    storage = RedisStorage.from_url("redis://localhost:6379/0")
    key = storage.resolve_context(user_id=995534610, chat_id=995534610)
    state = FSMContext(storage=storage, key=key)

    await state.update_data(user_data={"limit": 10, "limit_daily": 3})
    print("Обновили")

    data = await state.get_data()
    print("Данные в Redis:", data)

    await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())

'''from models.taro import TaroCard
import asyncio

from models.user import User

cards_data = [
     ('Старший Аркан', 'Звезда', 'Прямое', 'Надежда, вдохновение, ясность', 'ЗвездаПрямая.png'),
    ('Старший Аркан', 'Звезда', 'Перевернутое', 'Потеря надежды, обман, неясность', 'ЗвездаПеревернутая.png'),

    ('Старший Аркан', 'Умеренность', 'Прямое', 'Баланс, умеренность, гармония', 'УмеренностьПрямая.png'),
    ('Старший Аркан', 'Умеренность', 'Перевернутое', 'Избыточность, крайности, недостаток равновесия', 'УмеренностьПеревернутая.png')]
    

 
async def main():
  Перебираем все карты и добавляем их в базу данных
    for card in cards_data:
        await TaroCard.add(
            type=card[0],       # Тип карты (Старший Аркан / Младший Аркан)
            name=card[1],            # Название карты
            meaning=card[2],         # Значение карты (Прямое / Перевернутое)
            desc=card[3],            # Описание карты
            photo=card[4]            # Имя изображения карты
        )


    await User.update_per_id(995534610, limit=100)

if __name__ == "__main__":
    asyncio.run(main())'''