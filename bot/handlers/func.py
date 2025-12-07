import asyncio
import json

from aiogram import types
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext


from bot.handlers.natal import webapp_main_menu_neww
from bot.handlers.patner import Partner, partner_profile_kb, taro_compatibility_kb
from bot.handlers.redis_client import redis
from bot.keyboards.keyboard import pay, start
from models.taro import TaroCard
from models.user import User
from settings.config import settings
from tools.ai.patner import AiPartner
from tools.ai.tarolog import AiTarolog


async def handle_profile_save(message, state, webapp_data):
    user_id = message.from_user.id

    # 1) Сохраняем только разрешённые поля (без списаний лимитов)
    allowed_fields = {
        "user_name",
        "birth_day",
        "birth_month",
        "birth_year",
        "birth_hour",
        "birth_minute",
        "city",
        "zodiac",
        "natal_full_text",
    }
    filtered_data = {k: v for k, v in webapp_data.items() if k in allowed_fields}

    await User.update(id=user_id, **filtered_data)
    await state.clear()

    # 2) Клава и ответ
    keyboard = webapp_main_menu_neww(user_id)
    return await message.answer(
        "Профиль сохранён! В меню внизу тебя ожидает твоя персональная натальная карта:",
        reply_markup=keyboard,
    )


async def handle_profile_save_partner(message, state, webapp_data):
    user_id = message.from_user.id
    allowed_fields = {
        "user_name",
        "birth_day",
        "birth_month",
        "birth_year",
        "birth_hour",
        "birth_minute",
        "city",
        "zodiac",
        "natal_full_text",
    }
    filtered_data = {k: v for k, v in webapp_data.items() if k in allowed_fields}

    await User.update(id=user_id, **filtered_data)
    await state.clear()

    keyboard = partner_profile_kb(user_id)
    return await message.answer("Профиль сохранён! Теперь заполни данные партнера по кнопке внизу в меню:", reply_markup=keyboard)


async def handle_taro_card(message, state, webapp_data, taro_ai: AiTarolog):
    if "card" not in webapp_data:
        await message.answer("Ошибка: не выбрана карта.")
        return

    choosen_card = await TaroCard.get(id=int(webapp_data["card"]))
    user_id = message.from_user.id

    data = await state.get_data()
    user_question = data.get("user_question")
    if not user_question:
        await message.answer("Произошла непредвиденная ошибка, обратитись в поддержку.")
        return

    # 1) Атомно списываем лимит перед генерацией
    new_limit = await User.get_limit_by_id(user_id=user_id)
    if new_limit is None or new_limit < 1:
        await message.answer(
            "😢 Кончились лимиты на предсказания, но ты можешь пополнить их!",
            reply_markup=pay(user_id=user_id),
        )
        return
    await User.change_limit(uid=user_id, action="dec", count=1)
    new_limit = await User.get_limit_by_id(user_id=user_id)
    # 2) Удаляем старое сообщение с вопросом (если было)
    reply_message_id = data.get("reply_message")
    if reply_message_id:
        try:
            await message.bot.delete_message(chat_id=message.chat.id, message_id=reply_message_id)
        except Exception:
            pass

    # 3) Анимация ожидания
    frames = [
        "🔮 Перетасовываю карты…",
        "🌌 Подсматриваю в звёзды…",
        "🕯 Зажигаю свечи…",
        "📜 Переписываю судьбу…",
        "🪄 Шепчу заклинания…",
        "✨ Прогреваю хрустальный шар…",
        "🃏 Раскладываю колоду…",
        "🌙 Консультируюсь с Луной…",
        "💫 Призываю духов предков…",
        "🧙‍♀️ Ворчу над магическим котлом…",
    ]
    wait_msg = await message.answer(frames[0])

    async def animate():
        i = 1
        while True:
            await asyncio.sleep(0.5)
            try:
                await wait_msg.edit_text(frames[i % len(frames)])
            except TelegramBadRequest:
                break
            i += 1

    anim_task = asyncio.create_task(animate())

    try:
        # 4) Генерация ответа
        response = await taro_ai.answer(user_question, [choosen_card], conversations=[])
    except Exception as e:
        # если ИИ упал — вернём лимит
        await User.change_limit(uid=user_id, action="add", count=1)
        await message.answer(f"⚠️ Не получилось получить ответ. Попробуй ещё раз.\n({e})")
        return
    finally:
        anim_task.cancel()
        try:
            await wait_msg.delete()
        except Exception:
            pass

    # 5) Отправляем результат
    photo_path = str(settings.TARO_PATH / choosen_card.photo)
    caption = (
        f"🔮 {choosen_card.name}\n"
        f"Положение: {choosen_card.meaning}\n({choosen_card.type})\n\n"
        f"✨ Лови ответ:\n{response.get('text', '—')}\n\n"
        f"Осталось бесплатных расклад(ов): {new_limit}"
    )

    try:
        await message.answer_photo(
            types.FSInputFile(photo_path),
            caption=caption,
            reply_markup=start  # если у тебя это функция; если объект — верни как было
        )
    except Exception as e:
        await message.answer(f"⚠️ Картинка {choosen_card.photo} не найдена. ({e})")


async def profilee_partner(message: types.Message,  state: FSMContext, webapp_data: dict):
    print(20)
    user_id = message.from_user.id
    await state.set_state(Partner.waiting_for_partner)
    print(message.web_app_data.data)
    print("Профиль партнёра сохранён — загружаем данные из Redis")

    key = f"partner_data:{user_id}"
    data_json = await redis.get(key)
    if not data_json:
        await message.answer(
            "Ошибка: данные второй половинки не найдены. Сначала заполни профиль партнёра."
        )
        return

    partner = json.loads(data_json.decode("utf-8"))
    # Сохраняем в состояние, если нужно
    await state.update_data(partner_profile=partner)

    # Отправляем пользователю клавиатуру для выбора карты
    kb = taro_compatibility_kb(user_id, settings.WEBAPP_URL)
    await message.answer(
        "Профиль партнёра сохранён! Теперь ниже в меню нажми на кнопку и выбери карту для рассчета совместимости.",
        reply_markup=kb,
    )


async def handle_compatibility(message: types.Message, state: FSMContext, webapp_data: dict, partner_ai: AiPartner):
    user_id = message.from_user.id

    partner_data_json = await redis.get(f"partner_data:{user_id}")
    if not partner_data_json:
        return await message.answer("Ошибка: данные партнёра не найдены. Сначала заполни профиль партнёра.")
    partner_data = json.loads(partner_data_json.decode("utf-8"))

    user = await User.get(user_id=user_id)
    if not user:
        return await message.answer("Ошибка: профиль пользователя не найден.")

    card_id = webapp_data.get("card")
    if not card_id:
        return await message.answer("Ошибка: карта не выбрана.")
    card_obj = await TaroCard.get(id=int(card_id))
    if not card_obj:
        return await message.answer("Ошибка: выбранная карта не найдена.")

    # ⬇️ списываем лимит партнёрки ровно здесь
    new_left = await User.change_limit_partner(uid=user_id, action="dec", count=1)
    if new_left is None:
        return await message.answer(
            "😢 Кончились лимиты на совместимость, но ты можешь получить их!",
            reply_markup=pay(user_id=user_id),
        )
     # 3) Анимация ожидания
    frames = [
        "🔮 Перетасовываю карты…",
        "🌌 Подсматриваю в звёзды…",
        "🕯 Зажигаю свечи…",
        "📜 Переписываю судьбу…",
        "🪄 Шепчу заклинания…",
        "✨ Прогреваю хрустальный шар…",
        "🃏 Раскладываю колоду…",
        "🌙 Консультируюсь с Луной…",
        "💫 Призываю духов предков…",
        "🧙‍♀️ Ворчу над магическим котлом…",
    ]
    wait_msg = await message.answer(frames[0])

    async def animate():
        i = 1
        while True:
            await asyncio.sleep(0.5)
            try:
                await wait_msg.edit_text(frames[i % len(frames)])
            except TelegramBadRequest:
                break
            i += 1
    anim_task = asyncio.create_task(animate())

    prompt = (
        f"Пользователь: {user.user_name}, дата рождения: {user.birth_day}.{user.birth_month}.{user.birth_year}\n"
        f"Партнёр: {partner_data['name']}, дата рождения: {partner_data['birth_day']}.{partner_data['birth_month']}.{partner_data['birth_year']}\n"
        f"Выбранная карта:\n- {card_obj.name} ({card_obj.type}): {card_obj.meaning}\n\n"
        "Оцени совместимость в процентах (0–100) и дай один короткий совет на сегодня. Пиши легко и по делу."
    )

    try:
        response = await partner_ai.answer(prompt, [card_obj])
    except Exception as e:
        # опционально: вернуть списанный лимит, если хочешь «не брать за фейл»
        await User.change_limit_partner(uid=user_id, action="add", count=1)
        return await message.answer(f"⚠️ Не удалось получить ответ. Попробуй ещё раз.\n({e})")
    finally:
        anim_task.cancel()
        try:
            await wait_msg.delete()
        except Exception:
            pass
    caption = (
        f"🔮 {card_obj.name}\nТип: {card_obj.type}\nЗначение: {card_obj.meaning}\n\n"
        f"✨ Вот что говорит Таро о вашей совместимости:\n{response.get('text', '—')}\n\n"
        f"Осталось бесплатных лимитов: {new_left}"
    )
    photo_path = str(settings.TARO_PATH / card_obj.photo)
    try:
        await message.answer_photo(types.FSInputFile(photo_path), caption=caption, reply_markup=start)
    except Exception as e:
        await message.answer(f"⚠️ Картинка {card_obj.photo} не найдена. ({e})")
    
async def cat_game(message: types.Message, state: FSMContext, webapp_data: dict):
    user_id = message.from_user.id
    catu=await User.get(user_id=user_id)
    if catu.cat==True:
        await state.clear()
        await message.answer(
        "💫 Спасибо за игру, дорогой искатель магии! 🔮\n"
        "Ты уже испытал удачу и получил свои лимиты ✨.\n")
        return
    else:

    
        await User.change_limit(user_id, "add", 1)             
        await User.change_limit_daily(user_id, "add", 1)
        await User.change_limit_natal(user_id, "add", 1)
        await User.change_limit_partner(user_id, "add", 1)
        await User.update(id=user_id, cat=True)

        await message.answer(
                "✨ Поздравляю! 🔮\n"
                "Тебе начислено по 1 лимиту на все магические активности 🌙💫",reply_markup=start)
        await catu.update(id=catu.user_id,cat=True)


