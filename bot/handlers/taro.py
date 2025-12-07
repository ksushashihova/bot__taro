import json
from aiogram import F, Bot, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from bot.keyboards.keyboard import start
from bot.schemas.replies import MainMenuEnum
from bot.state.state import Vopros_await
from models.taro import TaroCard
from models.user import User
from tools.ai.tarolog import AiTarolog
from settings.config import settings

r = Router()
cancel_kb = types.ReplyKeyboardMarkup(
    keyboard=[[types.KeyboardButton(text="Отменить")]],
    resize_keyboard=True,
    
) 
@r.message(F.text == MainMenuEnum.vopros.value)
async def ask(message: types.Message, state: FSMContext, bot: Bot):
    user_id = message.from_user.id
    try:
        member = await bot.get_chat_member(chat_id="@babkagadalkataro", user_id=user_id)
        if member.status in ["member", "administrator", "creator"]:

            photo = types.FSInputFile(settings.PHOTO_PATHH)
            await message.answer_photo(
                photo=photo,
                caption="✨ Давай, выкладывай свой вопрос одним сообщением — не тяни, я долго ждать не буду!\nА потом сделаем расклад.\n\nСтрусила? Жми «Отмена», я не обижусь… сильно.",
                reply_markup=cancel_kb
            )
            await state.set_state(Vopros_await.vopros)
        else:
            await message.reply(
                "🌚 Бесплатные вопросы только для своих! Подписывайся на мой канал — https://t.me/babkagadalkataro — и можешь смело спрашивать"
            )
    except TelegramBadRequest:
        await message.reply(
            "⚠️ Не удалось проверить подписку. Убедись, что ты подписан на канал: https://t.me/babkagadalkataro"
        )

@r.message(Vopros_await.vopros)
async def process_user_question(message: types.Message, state: FSMContext, bot: Bot):
    if message.text == "Отменить":
        await state.clear()
        await message.answer("Ну ладно, в другой раз...", reply_markup=start)
        return
    text = message.text.strip()
    if len(text) < 10:
        await message.answer("⚠️ Карты в ступоре, я в шоке — такой вопрос не потянет на магию. Давай-давай, пиши поразвёрнутей!")
        return
    await state.update_data(user_question=text)
    await message.answer(
        "🌚 Готова узнать правду? Жми «Выбрать карту». А если сомнения одолели — «Отмена» рядом, не мучай себя!",
        reply_markup=game_kb(message.from_user.id),
    )
    await state.set_state(None)

def game_kb(uid: int, webapp_host=settings.WEBAPP_URL):
    return types.ReplyKeyboardMarkup(
        keyboard=[
            [types.KeyboardButton(text="🃏 Выбрать карту", web_app=types.WebAppInfo(url=f"{webapp_host}/taro/{uid}"))],
            [types.KeyboardButton(text="Отменить")]
        ],
        resize_keyboard=True,
        input_field_placeholder="Нажми на кнопку ниже 👇"
    )
@r.message(F.web_app_data)
async def web_app_data_handler(
    message: types.Message, state: FSMContext, taro_ai: AiTarolog
):
    import json
    from aiogram.types import FSInputFile

    webapp_data = json.loads(message.web_app_data.data)
    choosen_card = await TaroCard.get(id=int(webapp_data["card"]))
    

    user_id = message.from_user.id
    data = await state.get_data()
    user_question = data.get("user_question")

    if not user_question:
        await message.answer("Произошла непредвиденная ошибка, обратитесь в поддержку")
        return

    user_limit = await User.get_limit_by_id(user_id=user_id)
    await User.update(id=user_id, limit=user_limit - 1)

    wait_message = await message.answer("🔮")
    response = await taro_ai.answer(user_question, [choosen_card], conversations=[])
    await wait_message.delete()

    # 1. Отправляем КАРТИНКИ по очереди
    
        # Путь до файла картинки (если у тебя другой, поправь!)
    photo_path = str(settings.TARO_PATH / choosen_card.photo)
    caption = (
    f"🔮 {choosen_card.name}\nРасположение:{choosen_card.meaning}\n({choosen_card.type})\n\n"
    f"✨ Лови ответ:\n{response['text']}\n\n"
    f"Осталось бесплатных {user_limit - 1} расклад(ов) в этом месяце."
)

    try:
        await message.answer_photo(
            FSInputFile(photo_path),
            caption=caption,
            reply_markup=start
            # или "Markdown", если нужны спец. стили
        )
    except Exception as e:
        await message.answer(f"⚠️ Картинка {choosen_card.photo} не найдена. ({e})")
    
   
@r.message(F.text=="Отменить")
async def cancel(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("🔮 Подумай и возвращайся!", reply_markup=start)
