import json

from aiogram import Bot, F, Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder

from bot.handlers.daily import is_subscribed

from bot.handlers.natal import webapp_main_menu_new, webapp_main_menu_new_p
from bot.handlers.redis_client import redis
from bot.keyboards.keyboard import get_tariffs, pay, podpiska
from models.user import User
from settings.config import settings

r = Router()


class Partner(StatesGroup):
    waiting_for_partner = State()
    waiting_for_partner_photo = State()
    waiting_for_pp = State()


def partner_start():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Рассчитать!", callback_data="part"),
                InlineKeyboardButton(text="Отменить", callback_data="cancel"),
            ]
        ]
    )


async def load_partner_data_to_state(user_id: int, state: FSMContext) -> bool:
    key = f"partner_data:{user_id}"
    data_json = await redis.get(key)
    if data_json:
        data_str = data_json.decode("utf-8")
        partner_data = json.loads(data_str)
        await state.update_data(partner_profile=partner_data)
        return True
    return False


def partner_profile_kb(user_id: int):
    url = f"{settings.WEBAPP_URL}/partner/profile/{user_id}"
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="🧑‍🤝‍🧑 Ввести данные партнёра", web_app=WebAppInfo(url=url)
                )
            ],
            [KeyboardButton(text="Отменить")],
        ],resize_keyboard=True
    )

def taro_compatibility_kb(user_id: int, webapp_host: str):
    url = f"{settings.WEBAPP_URL}/partner/taro/{user_id}"
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🃏 Выбрать карту", web_app=WebAppInfo(url=url))],
            [KeyboardButton(text="Отменить")],
        ],resize_keyboard=True
    )


@r.message(Command("compatibility"))
@r.message(F.text == "❤️ Гадание по фото на совместимость")
async def compatibility(message: types.Message, state: FSMContext):
    photo = types.FSInputFile(settings.PHOTO_PARTNER)
    await message.answer_photo(
        photo=photo,
        caption = (
            "🔮 Инструкция по гаданию на совместимость:\n\n"
            "✨ В меню нажми «Рассчитать!». \n"
            "✨ Сначала отправь фото второй половинки, чтобы я смогла его просканировать.\n"
            "✨ Заполни свои данные (если ещё не заполнял) по кнопке в меню.\n"
            "✨ Далее в том же меню выбери «Данные партнёра» и добавь имя и дату рождения.\n"
            "✨ Когда всё будет готово, выбери внизу «Выбрать карту» и укажи её.\n"
            "✨ После этого нажми «Совместимость» — я рассчитаю ваш процент любви.\n\n"
            "💞 Ты получишь цифру и мой личный совет, как усилить связь именно сегодня.") ,reply_markup=partner_start())
            



@r.callback_query(F.data == "part")
async def ask_partner_photo(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    await callback.message.delete()
    user_id = callback.from_user.id
    user = await User.get(user_id=user_id)
    limit = user.limit_partner
    if not await is_subscribed(bot, user_id):
        await callback.answer()
        photo = types.FSInputFile(settings.PHOTO_PATH_CAT)
        await callback.message.answer_photo(
            photo=photo,
            caption="🌚 Бесплатные вопросы только для своих! Подпишись на <b>оба</b> мои канала — и можешь пользоваться всеми услугами!",
            reply_markup=podpiska,
        )
        return
    await callback.answer()
    await callback.message.answer("Пожалуйста, пришли фото второй половинки в чат!")
    await state.set_state(Partner.waiting_for_partner_photo)

@r.message(Partner.waiting_for_partner_photo, F.photo)
async def receive_partner_photo(message: types.Message, state: FSMContext):
    user_id = message.from_user.id

    # --- анти-дабл: замок на попытку списания/сессии совместимости
    
    file_id = message.photo[-1].file_id
    await redis.set(f"partner_photo_file_id:{user_id}", file_id, ex=300)
    await state.update_data(partner_photo_file_id=file_id)

    await message.answer("Фото сохранено! Теперь можешь продолжать вводить данные партнёра по кнопке внизу в меню.")

    user = await User.get(user_id=user_id)
    if user and user.birth_day:
        kb = partner_profile_kb(user_id)
        await message.answer("Заполни профиль второй половинки:", reply_markup=kb)
    else:
        await state.clear()
        await message.answer(
            "Нажми на кнопку 'Ввести данные партнёра' в меню снизу.",
            reply_markup=webapp_main_menu_new_p(user_id=user_id),
        )

@r.message(Partner.waiting_for_partner)
async def start_compatibility(message: types.Message, state: FSMContext):
    await state.clear()
    print(18)
    user_id = message.from_user.id
    loaded = await load_partner_data_to_state(user_id, state)
    if not loaded:
        await message.answer(
            "Данные партнёра не найдены. Сначала введи данные партнёра."
        )
        return

    await message.answer(
        "Данные партнёра загружены, выбирай карту для совместимости по кнопке внизу в меню.",
        reply_markup=taro_compatibility_kb(user_id, settings.WEBAPP_URL),
    )

    await state.set_state("compatibility_selected")
