import asyncio

from aiogram import F, Router, html, types
from aiogram.enums import ChatAction
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    FSInputFile,
    Message,
)

from bot.keyboards.keyboard import message_lk, start

from models.user import User
from settings.config import settings

r = Router()


@r.message(Command("start"))
@r.message(CommandStart(deep_link=True, magic=(F.args == "start")))
async def start_message(message: Message, command: CommandObject):
    photo = FSInputFile(settings.PHOTO_PATH)
    await message.bot.send_chat_action(
        chat_id=message.chat.id, action=ChatAction.TYPING
    )
    await asyncio.sleep(0.5)
    await message.answer_photo(
        photo=photo,
        caption=(
            f"🌙 Привет, {html.bold(html.quote(message.from_user.full_name))}!\n\n"
            "Ты в лучших руках — твоя персональная гадалка уже готова раскинуть карты, подсветить путь и приправить всё это щепоткой магии и иронии.\n\n"
            "Меню внизу — выбирай свой ритуал и следуй инструкциям!"
        ),
        reply_markup=start, 
    )
 
    user = await User.get(user_id=message.from_user.id)
    if not user:
 
        user = await User.add(
            user_id=message.from_user.id,
            user_name=message.from_user.username,
            
    
        )

        # Если зашли по рефералке — начисляем бонус
        if command.args:
            try:
                referal_user = int(command.args)
                referal = await User.get(user_id=referal_user)
                if referal:
                    await User.change_limit(referal_user, action="add", count=2)
                    await User.change_limit_daily(referal_user, action="add", count=3)
                    await message.bot.send_message(
                        chat_id=referal_user,
                        text=f"🎉 Поздравляем! Твой друг {message.from_user.full_name} только что зарегистрировался и ты получил 2 бесплатных расклада и 3 предсказания.",
                    )
                else:
                    print(f"⚠️ Реферал с ID {referal_user} не найден в базе.")
            except ValueError:
                print(f"❌ Ошибка: аргумент {command.args} не является числом")
    else:
        # Если юзер уже есть — ничего делать не надо
        pass
@r.message(F.text == "🌙 Личные услуги")
async def personal_services(message: types.Message):
    await message.reply(
        "Заказать платные индивидуальные услуги (расклад / гадание / матрица / натальная карта и т.д.) "
        "можно, перейдя по ссылке: "
        "<a href='https://t.me/asi4ka2442'>@asi4ka2442</a>")
      

@r.message(F.text=="✨ Получить предсказание")
async def get_message(message: types.Message):
    photo = types.FSInputFile(settings.PHOTO_PATHHH)
    await message.answer_photo(
                photo=photo,
                caption="🔮 Одно личное магическое предсказание — или подпишись и кайфуй от волшебства каждый день.\n\n Выбирай свой режим магии!",
                reply_markup=message_lk
            )

@r.message(F.text=="📖 Инструкция")
async def inst(message: types.Message):
    await message.reply(
        "Инструкция по работе с Таро-ботом:\n\n"

        "✨ Жми «Задать вопрос» и пиши всё, что просит душа — от «Мучается ли без меня бывший?» до «Когда я стану миллионером?» (фантазию не ограничиваю).\n"

        "✨ После вопроса появится кнопка «Получить карту». Не тяни — жми!\n"

        "✨ Выбирай карту по настроению, и я сразу пришлю тебе твой эксклюзивный расклад.\n"

        "✨ Не забывай: у меня есть и персональные предсказания на день — они помогут не упустить магию момента.\n"

        "✨ А если хочешь быть всегда в курсе, что там звёзды для тебя придумали — подключай ежедневную рассылку предсказаний! Магия любит постоянство.",
            )
