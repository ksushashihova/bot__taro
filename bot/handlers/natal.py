import re
from aiogram import Bot, F, Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, WebAppInfo
 
from bot.handlers.daily import is_subscribed
from bot.keyboards.keyboard import  pay, podpiska,start
from models.user import User
from settings.config import settings

r = Router()

# --- Inline Keyboards ---

def natal_start():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Рассчитать!", callback_data="natalk"),
                InlineKeyboardButton(text="Отменить", callback_data="cancel"),
            ]
        ]
    )

def webapp_main_menu_old(user_id: int):
    url = settings.WEBAPP_URL
    return ReplyKeyboardMarkup(
        resize_keyboard=True,
        keyboard=[
            [
                KeyboardButton(
                    text="👤 Сменить данные",
                    web_app=WebAppInfo(url=f"{url}/webapp/profile/{user_id}"),
                ),
                KeyboardButton(
                    text="🌌 Твоя натальная карта",
                    web_app=types.WebAppInfo(url=f"{url}/webapp/natal/{user_id}"),
                ),
            ],[
                KeyboardButton(text="Отменить"
                
            )]
        ]
    )

def webapp_main_menu_new(user_id: int):
    url = settings.WEBAPP_URL
    return ReplyKeyboardMarkup(
        resize_keyboard=True,
        keyboard=[
            [
                KeyboardButton(
                    text="👤 Профиль",
                    web_app=types.WebAppInfo(url=f"{url}/webapp/profile/{user_id}"),
                )
            ],[
                KeyboardButton(text="Отменить"
                
            )]
        ]
    )

def webapp_main_menu_new_p(user_id: int):
    url = settings.WEBAPP_URL
    return ReplyKeyboardMarkup(
        resize_keyboard=True,
        keyboard=[
            [
                KeyboardButton(
                    text="👤 Профиль",
                    web_app=types.WebAppInfo(url=f"{url}/patner/profile/{user_id}"),
                )
            ],[
                KeyboardButton(text="Отменить"
                
            )]
        ]
    )

def webapp_main_menu_neww(user_id: int):
    url = settings.WEBAPP_URL
    return ReplyKeyboardMarkup(
        resize_keyboard=True,
        keyboard=[
            [
                KeyboardButton(
                    text="🌌 Твоя натальная карта",
                    web_app=types.WebAppInfo(url=f"{url}/webapp/natal/{user_id}"),
                )
            ],[
                KeyboardButton(text="Отменить"
                
            )]
        ]
    )

# --- Main Handler ---

async def send_natal_menu(user_id: int, message: types.Message, bot: Bot):
    user = await User.get(user_id=user_id)
    x = user.limit_natal

    if not await is_subscribed(bot, user_id):
        photo = types.FSInputFile(settings.PHOTO_PATH_CAT)
        await message.answer_photo(
            photo=photo,
            caption="🌚 Бесплатные вопросы только для своих! Подпишись на <b>оба</b> мои канала — и можешь пользоваться всеми услугами!",
            reply_markup=podpiska,
        )
        return

    if user.birth_day:
        if user.natal_full_text:
                await message.answer(
                "🔮 Ты можешь посмотреть своё текущее гадание или изменить данные, чтобы открыть новую карту. ✨\n\n"
                "💡 Помни: смена данных и получение новой карты — платные услуги, а старая карта будет обнулена.\n\n"
                f"Сейчас у тебя {x} беспатных лимитов",
                reply_markup=webapp_main_menu_old(user_id),
            )
        else:
            await message.answer(
            "🌌 Твои данные уже сохранены, но звёзды ждут, чтобы сложиться в твою натальную карту. ✨\n\n"
            "Нажми «Получить натальную карту» и открой своё небесное предсказание, или смени данные.\n\n"
            f"Сейчас у тебя {x} беспатных лимитов",

                        reply_markup=webapp_main_menu_old(user_id),
                    )
    else:
        await message.answer(
        "🌌 Чтобы получить свою натальную карту, введи дату, время и место рождения ✨\n\n"
        "После этого я открою тебе твой небесный портрет."
        , reply_markup=webapp_main_menu_new(user_id)
            )

@r.message(Command("prediction"))
@r.message(F.text == "🌌 Натальная карта")
async def natal_menu_handlerr(message: types.Message):
    photo = types.FSInputFile(settings.PHOTO_NATAL)
    await message.answer_photo(
        photo=photo,
        caption = (
                "🔮 Инструкция к Натальной карте:\n\n"
                "✨ Жми «Рассчитать!» в меню.\n"
                "✨ Дальше выбери в меню внизу «Данные» и заполни свои имя, дату, время и место рождения.\n"
                "✨ Нажми «Сохранить», и я рассчитаю твою уникальную натальную карту.\n"
                "✨ Чтобы ее открыть, нажми на «Натальная карта»\n"
                "✨ Получи одно предсказание бесплатно — подарок от меня, твоей Таро-гадалки.\n\n"
                "💌 Внутри тебя ждёт твоя личная натальная карту и советы, "
                "чтобы твой год сложился так, как ты мечтаешь."
            ),reply_markup=natal_start())

@r.callback_query(F.data == "natalk")
async def natal_menu_handler(callback: types.CallbackQuery):
    try:
        await callback.message.delete()
    except Exception:
        pass
    await send_natal_menu(callback.from_user.id, callback.message, callback.bot)
    await callback.answer()

@r.callback_query(F.data == "cancel")
async def cancel_handler(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.answer()
    await callback.message.answer("Действие отменено", reply_markup=start)