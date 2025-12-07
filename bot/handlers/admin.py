# admin_mailing.py

from aiogram import Router, types, F
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

ADMIN_ID = 995534610  # твой Telegram user_id
r= Router()

class MailState(StatesGroup):
    waiting_for_text = State()
    waiting_for_photo = State()
def setup_admin_router(redis):
    @r.message(F.text == "✍️ Завести рассылку")
    async def start_mail_input(message: types.Message, state: FSMContext):
        if message.from_user.id != ADMIN_ID:
            return
        await message.answer("Пришли текст рассылки.")
        await state.set_state(MailState.waiting_for_text)

    @r.message(MailState.waiting_for_text)
    async def save_mail_text(message: types.Message, state: FSMContext):
        await state.update_data(text=message.text)
        await message.answer("Теперь пришли фото (или напиши 'нет').")
        await state.set_state(MailState.waiting_for_photo)

    @r.message(MailState.waiting_for_photo)
    async def save_mail_photo(message: types.Message, state: FSMContext):
        data = await state.get_data()
        text = data.get("text")
        photo = message.photo[-1].file_id if message.photo else None
        if not photo and message.text and message.text.lower() == "нет":
            photo = None

        from bot.handlers.broadcast import save_mail_to_redis
        await save_mail_to_redis(redis, text, photo)
        await message.answer("Сообщение для рассылки сохранено!")
        await state.clear()

@r.message(F.text)
async def hello(message: types.Message):
    await message.answer(text="Выбери команду в меню!")

