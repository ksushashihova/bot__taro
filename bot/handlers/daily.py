from aiogram.exceptions import TelegramBadRequest
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, FSInputFile, message

from bot.keyboards.keyboard import get_tariffs
from models.user import User
from settings.config import settings
from tools.ai.daily import AiDaily 


r = Router()  # Новый чистый роутер

async def send_daily_message(user_id: int, bot: Bot):
    ai_daily = AiDaily(ai="openai", model="gpt-3.5-turbo")
    conversations = []
    response = await ai_daily.answer("", conversations)
    card = response["cards"][0]
    photo = FSInputFile(settings.TARO_PATH / card["photo"])
    await bot.send_photo(
        chat_id=user_id,
        photo=photo,
        caption=(
            f"🃏 Тебе выпала карта: {card['name']}!\n"
            f"(Значение: {card['meaning']})\n\n"
            f"Предсказание: {response['text']}"
        )
    )

CHANNEL = "@babkagadalkataro"

async def is_subscribed(bot, user_id):
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL, user_id=user_id)
        print('member.status:', member.status) 
        return member.status in ["member", "administrator", "creator"]
    except TelegramBadRequest:
        return False

@r.callback_query(F.data == "now")
async def now(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id

    # Проверка подписки
    if not await is_subscribed(bot, user_id):
        await callback.answer()
        return await callback.message.answer(
            "🌚 Бесплатные предсказания только для своих! Подписывайся на мой канал — https://t.me/babkagadalkataro — и можешь смело спрашивать"
        )

    z = await User.get_by_limit_daily(user_id=user_id)
    if z <= 0:
        await callback.answer()
        return await callback.message.answer(
            "😢 Кончились лимиты на предсказания, но ты можешь купить их!",
            reply_markup=get_tariffs(),
        )

    await User.update(id=user_id, limit_daily=z - 1)
    await callback.answer()
    await bot.send_message(chat_id=user_id, text='🌙 Генерирую магию...')
    await send_daily_message(user_id=user_id, bot=bot)

@r.callback_query(F.data == "every")
async def every(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id

    # Проверка подписки
    if not await is_subscribed(bot, user_id):
        await callback.answer()
        return await callback.message.answer(
            "🌚 Бесплатные предсказания только для своих! Подписывайся на мой канал — https://t.me/babkagadalkataro — и можешь смело спрашивать"
        )

    subscribed = await User.get_by_notify(user_id=user_id)
    if subscribed:
        await callback.answer()
        return await callback.message.answer("🖤 Ты уже подписались на напоминания!")

    await User.update(id=user_id, notify=True)
    await callback.answer()
    await callback.message.answer("🖤 Готово! Предсказание на день будет приходить каждый день в 12:00 по МСК.")

@r.callback_query(F.data == "off")
async def stop_every(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id

    # Проверка подписки
    if not await is_subscribed(bot, user_id):
        await callback.answer()
        return await callback.message.answer(
            "🌚 Бесплатные предсказания только для своих! Подписывайся на мой канал — https://t.me/babkagadalkataro — и можешь смело спрашивать"
        )

    x = await User.get_by_notify(user_id=user_id)
    if not x:
        await callback.answer()
        await callback.message.answer("😢 Ты еще не подписан на рассылку предсказаний!")
    else:
        await User.update(id=user_id, notify=False)
        await callback.answer()
        await callback.message.answer("✖️ Рассылка остановлена!")
