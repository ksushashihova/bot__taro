import json

from aiogram import Bot, F, Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from redis.asyncio import Redis

from bot.handlers.redis_client import redis
from models.enums import ZodiacSign
from models.user import User



ADMIN_IDS = [995534610]
ADMIN_ID = 995534610  
r = Router()
class HoroscopeState(StatesGroup):
    waiting_for_sign = State()
    waiting_for_text = State()
    waiting_for_photo = State()







@r.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return await message.answer("❌ У тебя нет доступа")

    keyboard = types.ReplyKeyboardMarkup(
        keyboard=[
            [
                types.KeyboardButton(text="Задатьгор23445"),
                types.KeyboardButton(text="Задатьпосл48848"),
                types.KeyboardButton(text="задатьрекламу3737"),
                types.KeyboardButton(text="Отмена"),
            ]],resize_keyboard=True,
        input_field_placeholder="Выбери действие",
    )
    await message.answer("📋 Админ-панель", reply_markup=keyboard)


@r.message(F.text == "Отмена")
async def cancel_state(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("🚫 Действие отменено.")
    await admin_panel(message)



@r.message(F.text == "Задатьгор23445")
async def start_horoscope_input(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    kb = types.InlineKeyboardMarkup(
        inline_keyboard=[
            [
                types.InlineKeyboardButton(
                    text=sign.value.title(), callback_data=f"sethor_{sign.value}"
                )
            ]
            for sign in ZodiacSign
        ]
    )
    await message.answer("Для какого знака хочешь задать гороскоп?", reply_markup=kb)
    await state.set_state(HoroscopeState.waiting_for_sign)


@r.callback_query(F.data.startswith("sethor_"), HoroscopeState.waiting_for_sign)
async def sethor_sign(cb: types.CallbackQuery, state: FSMContext):
    sign = cb.data.removeprefix("sethor_")
    await state.update_data(sign=sign)
    await cb.message.edit_text(f"Введи текст гороскопа для {sign.title()}:")
    await state.set_state(HoroscopeState.waiting_for_text)
    await cb.answer()


@r.message(HoroscopeState.waiting_for_text)
async def save_horoscope_text(message: types.Message, state: FSMContext):
    await state.update_data(text=message.text)
    await message.answer("Теперь пришли фото (или напиши 'нет').")
    await state.set_state(HoroscopeState.waiting_for_photo)


@r.message(HoroscopeState.waiting_for_photo)
async def save_horoscope_photo(message: types.Message, state: FSMContext):
    data = await state.get_data()
    sign = data["sign"]
    text = data["text"]
    photo = message.photo[-1].file_id if message.photo else None
    if not photo and message.text and message.text.lower() == "нет":
        photo = None
    await save_horoscope_to_redis(redis, sign, text, photo)
    await message.answer(f"Гороскоп для {sign.title()} сохранён!")
    await state.clear()


async def save_horoscope_to_redis(
    redis: Redis, sign: str, text: str, photo: str | None
):
    value = json.dumps({"text": text, "photo": photo})
    await redis.set(f"horoscope:{sign}", value)


async def get_horoscope_from_redis(redis: Redis, sign: str):
    data = await redis.get(f"horoscope:{sign}")
    if not data:
        return None
    return json.loads(data)


async def scheduled_horoscope_broadcast(bot: Bot, redis: Redis):
    users = await User.get_all_by_creterias(horoscope_notify=True)
    sent, errors = 0, 0
    for user in users:
        if not user.zodiac:
            continue
        mail = await get_horoscope_from_redis(redis, user.zodiac)
        if not mail:
            continue
        try:
            if mail["photo"]:
                await bot.send_photo(user.user_id, mail["photo"], caption=mail["text"])
            else:
                await bot.send_message(user.user_id, mail["text"])
            sent += 1
        except Exception as e:
            print(f"Ошибка отправки {user.user_id}: {e}")
            errors += 1
    print(f"Гороскоп-рассылка завершена: {sent} отправлено, {errors} ошибок.")


def shed(bot: Bot):
    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
    scheduler.add_job(
        scheduled_horoscope_broadcast,
        "cron",
        hour=12,
        minute=00,  
        args=[bot, redis],
    )
    scheduler.start()
