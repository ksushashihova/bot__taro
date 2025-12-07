
from aiogram import Bot, F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from bot.handlers.daily import is_subscribed
from bot.handlers.redis_client import redis
from bot.handlers.shed import get_horoscope_from_redis
from bot.keyboards.keyboard import podpiska, start
from models.enums import ZodiacSign
from models.user import User
from settings.config import settings

r = Router()



# ---------- Клавиатуры ----------

def zodiac_keyboard():
    emoji = {
        "aries": "♈", "taurus": "♉", "gemini": "♊", "cancer": "♋",
        "leo": "♌", "virgo": "♍", "libra": "♎", "scorpio": "♏",
        "sagittarius": "♐", "capricorn": "♑", "aquarius": "♒", "pisces": "♓",
    }
    btns, row = [], []
    for i, sign in enumerate(ZodiacSign):
        key = sign.name.lower()
        row.append(
            InlineKeyboardButton(
                text=f"{emoji.get(key, '✨')} {sign.value}",
                callback_data=f"zodiac_{key}",
            )
        )
        if (i + 1) % 3 == 0:
            btns.append(row)
            row = []
    if row:
        btns.append(row)
    return InlineKeyboardMarkup(inline_keyboard=btns)


def zodiac_start():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Выбрать знак зодиака", callback_data="zodiacc")]
        ]
    )


def horoscope_options_keyboard():
    return ReplyKeyboardMarkup(
        resize_keyboard=True,
        keyboard=[
            [KeyboardButton(text="Сменить знак")],
            [KeyboardButton(text="Отключить рассылку гороскопа")],
            [KeyboardButton(text="Получить гороскоп на день сейчас")],
            [KeyboardButton(text="Отменить")],
        ],
    )


def horoscope_options_keyboard_l():
    return ReplyKeyboardMarkup(
        resize_keyboard=True,
        keyboard=[
            [KeyboardButton(text="Включить рассылку гороскопа")],
            [KeyboardButton(text="Получить гороскоп на день сейчас")],
            [KeyboardButton(text="Отменить")],
        ],
    )


def horoscope_options_keyboard_no():
    return ReplyKeyboardMarkup(
        resize_keyboard=True,
        keyboard=[
            [KeyboardButton(text="Сменить знак")],
            [KeyboardButton(text="Включить рассылку гороскопа")],
            [KeyboardButton(text="Получить гороскоп на день сейчас")],
            [KeyboardButton(text="Отменить")],
        ],
    )


def astral_start():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Получить!", callback_data="gorol"),
                InlineKeyboardButton(text="Отменить", callback_data="cancel"),
            ]
        ]
    )


# ---------- Стартовый экран ----------

@r.message(Command("astral"))
@r.message(F.text == "🌙 Гороскоп")
async def ask(message: types.Message):
    photo = types.FSInputFile(settings.PHOTO_ASTRAL)
    m = await message.answer_photo(
        photo=photo,
        caption=(
            "🔮 Инструкция по мемному гороскопу:\n\n"
            "✨ Нажми «Получить» в меню.\n"
            "✨ Далее выбери свой знак зодиака — от него зависят твои звёздные предсказания.\n"
            "✨ Нажми «Подписаться», и я буду присылать тебе гороскоп каждый день прямо сюда 🌙\n\n"
            "✨ В любой момент можно сменить знак или отключить рассылку.\n"
            "✨ А можешь прямо сейчас узнать, что приготовили звёзды на сегодня ✨"
        ),
        reply_markup=astral_start(),
    )
    # можно сохранить message_id если нужно управлять дальше
    # await state.update_data(gor_msg=m.message_id)


# ---------- Кнопка «Получить!» ----------

@r.callback_query(F.data == "gorol")
async def goroskop(callback: CallbackQuery, bot: Bot, state: FSMContext):
    await callback.message.delete()
    user_id = callback.from_user.id
    user = await User.get(user_id=user_id)

    if not user or user.zodiac is None:
        m = await callback.message.answer(
            "🔮 Чтобы получать рассылку твоего личного гороскопа, "
            "сначала выбери свой знак зодиака. ✨\n\n"
            "После этого ты сможешь получить гороскоп на день или подписаться на ежедневную рассылку. 🌙\n\n"
            "💫 Ты всегда можешь отменить рассылку или выбрать другой знак в любое время.",
            reply_markup=zodiac_start(),
        )
        await state.update_data(gor_msg=m.message_id)
        await callback.answer()
        return

    # Пользователь уже выбирал знак
    if user.horoscope_notify:
        m = await callback.message.answer(
            "🔮 Вижу, что ты уже подписан на мою рассылку гороскопа. ✨\n\n"
            "Ты можешь сменить знак зодиака, отключить рассылку или "
            "получить свой гороскоп на день прямо сейчас 🌙",
            reply_markup=horoscope_options_keyboard(),
        )
    else:
        m = await callback.message.answer(
            "🔮 Вижу, что ты ещё не подписан на мою рассылку гороскопа... ✨\n\n"
            "Подключи рассылку и я начну присылать тебе магические предсказания каждый день 🌙\n"
            "А можешь прямо сейчас узнать, что приготовили звёзды на сегодня ✨",
            reply_markup=horoscope_options_keyboard_no(),
        )

    await state.update_data(gor_msg=m.message_id)
    await callback.answer()


# ---------- Выбор знака ----------

@r.message(F.text == "Сменить знак")
async def choose_zodiac(message: types.Message, state: FSMContext):
    data = await state.get_data()
    msg_id = data.get("gor_msg")
    if msg_id:
        try:
            await message.bot.delete_message(chat_id=message.from_user.id, message_id=msg_id)
        except TelegramBadRequest:
            pass
    m = await message.answer("Выбери свой знак зодиака:", reply_markup=zodiac_keyboard())
    await state.update_data(gor_msg=m.message_id)


@r.callback_query(F.data == "zodiacc")
async def choose_zodiac_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.delete()
    m = await callback.message.answer("Выбери свой знак зодиака:", reply_markup=zodiac_keyboard())
    await state.update_data(gor_msg=m.message_id)
    await callback.answer()


@r.callback_query(F.data.startswith("zodiac_"))
async def set_zodiac_handler(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    sign_name = callback.data.removeprefix("zodiac_").upper()

    try:
        sign = ZodiacSign[sign_name]
    except KeyError:
        await callback.answer("Ошибка: неизвестный знак!", show_alert=True)
        return

    await User.update_zodiac(user_id=user_id, zodiac=sign.name.lower())

    # чистим предыдущую подсказку, если была
    data = await state.get_data()
    msg_id = data.get("gor_msg")
    if msg_id:
        try:
            await callback.bot.delete_message(chat_id=user_id, message_id=msg_id)
        except TelegramBadRequest:
            pass

    subscribed = await User.get_by_notify_goro(user_id=user_id)

    if subscribed:
        m = await callback.message.answer(
            f"✨ Ты выбрал знак зодиака: <b>{sign.value}</b> 🌙\n\n"
            "🔮 Вижу, что ты уже подписан на мою рассылку гороскопа. ✨\n"
            "Можешь сменить знак, отключить рассылку или получить гороскоп на день прямо сейчас.",
            reply_markup=horoscope_options_keyboard(),
        )
    else:
        m = await callback.message.answer(
            f"✨ Ты выбрал знак зодиака: <b>{sign.value}</b> 🌙\n\n"
            "🔮 Теперь ты можешь подключить мою ежедневную рассылку гороскопа "
            "или прямо сейчас узнать, что приготовили звёзды на сегодня ✨",
            reply_markup=horoscope_options_keyboard_l(),
        )

    await state.update_data(gor_msg=m.message_id)
    await callback.answer("Сохранено!")


# ---------- Подписка / Отписка ----------

@r.message(F.text == "Включить рассылку гороскопа")
async def every(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id

    # чистим предыдущее сервисное сообщение
    data = await state.get_data()
    msg_id = data.get("gor_msg")
    if msg_id:
        try:
            await message.bot.delete_message(chat_id=user_id, message_id=msg_id)
        except TelegramBadRequest:
            pass

    if not await is_subscribed(bot, user_id):
        photo = types.FSInputFile(settings.PHOTO_PATH_CAT)
        m = await message.answer_photo(
            photo=photo,
            caption=("🌚 Бесплатные вопросы только для своих! Подпишись на <b>оба</b> мои канала — "
                     "и можешь пользоваться всеми услугами!"),
            reply_markup=podpiska,
        )
        await state.update_data(gor_msg=m.message_id)
        return

    subscribed = await User.get_by_notify_goro(user_id=user_id)
    if subscribed:
        m = await message.answer("🖤 Ты уже подписан на напоминания!", reply_markup=start)
        await state.update_data(gor_msg=m.message_id)
        return

    await User.update(id=user_id, horoscope_notify=True)

    m = await message.answer(
        "🖤 Готово! Гороскоп на день будет приходить каждый день в 12:00 по МСК.",
        reply_markup=start,
    )
    await state.update_data(gor_msg=m.message_id)


@r.message(F.text == "Отключить рассылку гороскопа")
async def stop_every(message: types.Message, state: FSMContext):
    user_id = message.from_user.id

    data = await state.get_data()
    msg_id = data.get("gor_msg")
    if msg_id:
        try:
            await message.bot.delete_message(chat_id=user_id, message_id=msg_id)
        except TelegramBadRequest:
            pass

    x = await User.get_by_notify_goro(user_id=user_id)
    if not x:
        m = await message.answer("😢 Ты ещё не подписан на рассылку предсказаний!", reply_markup=start)
        await state.update_data(gor_msg=m.message_id)
        return

    await User.update(id=user_id, horoscope_notify=False)

    m = await message.answer("✖️ Рассылка остановлена!", reply_markup=start)
    await state.update_data(gor_msg=m.message_id)


# ---------- «Получить гороскоп на день сейчас» (бесплатно) ----------

@r.message(F.text == "Получить гороскоп на день сейчас")
async def now(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id

    # чистим предыдущее сервисное сообщение
    data = await state.get_data()
    msg_id = data.get("gor_msg")
    if msg_id:
        try:
            await message.bot.delete_message(chat_id=user_id, message_id=msg_id)
        except TelegramBadRequest:
            pass

    # подписка на каналы — обязательна
    if not await is_subscribed(bot, user_id):
        photo = types.FSInputFile(settings.PHOTO_PATH_CAT)
        m = await message.answer_photo(
            photo=photo,
            caption=("🌚 Бесплатные вопросы только для своих! Подпишись на <b>оба</b> мои канала — "
                     "и можешь пользоваться всеми услугами!"),
            reply_markup=podpiska,
        )
        await state.update_data(gor_msg=m.message_id)
        return

    user = await User.get(user_id=user_id)
    if not user or not user.zodiac:
        await message.answer("Сначала выбери свой знак зодиака!")
        return

    mail = await get_horoscope_from_redis(redis, user.zodiac)
    if not mail:
        await message.answer("Гороскоп для твоего знака ещё не задан.", reply_markup=start)
        return

    if mail.get("photo"):
        m = await bot.send_photo(user_id, mail["photo"], caption=mail["text"])
    else:
        m = await bot.send_message(user_id, mail["text"])

    await message.answer("Гороскоп отправлен!", reply_markup=start)
    await state.update_data(gor_msg=m.message_id)
