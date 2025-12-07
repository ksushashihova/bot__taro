from aiogram import F, Bot, Router
from aiogram import types
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery, SuccessfulPayment 
from bot.keyboards.cb_data import TarifCB
from bot.keyboards.keyboard import get_tariffs, pay_concrete
from settings.config import settings
from settings.logger import bot_logger

r = Router()



@r.message(F.text == "💳 Оформить подписку")
async def pay_1(message: Message):
    await message.reply(
        "🪄 Если все бесплатные вопросы и личные предсказания использованы, то волшебство не заканчивается:\n\n"
        "Добавь новые лимиты и я снова с радостью открою для тебя магические тайны.\n",
        reply_markup=get_tariffs(),
    )


@r.callback_query(F.data == "podpiska")
async def pay_2(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(
        "🪄 Если все бесплатные вопросы и личные предсказания использованы, то волшебство не заканчивается:\n\n"
        "Добавь новые лимиты и я снова с радостью открою для тебя магические тайны.\n",
        reply_markup=get_tariffs(),
    )


@r.callback_query(TarifCB.filter(F.title.startswith("layout")))
async def handle_three_spreads(callback: CallbackQuery, callback_data: TarifCB, bot: Bot):
    count = callback_data.value
    amount = callback_data.price
    tariff_title = callback_data.title

    match tariff_title:
        case "layout":
            invoice_link = await bot.create_invoice_link(
            title=f"🔮 Оплата {count} раскладов",
            description=f"▶️ Назначение: 🔮 {count} расклада.\n\n"
                        "Если возникнут вопросы — пишите @nina5654",
            prices=[LabeledPrice(label=f"{count} расклада", amount=amount)],
            provider_token="",  # Оставляем пустым для Telegram Stars
            payload=f"layout_{count}",
            currency="XTR"
        )
            
            markup = types.InlineKeyboardMarkup(
            inline_keyboard=[
                [types.InlineKeyboardButton(text="💫 Оплатить звёздами", url=invoice_link)]
            ]
        )

            await callback.message.answer(
                f"Вы выбрали {count} расклад(ов) за {amount} ⭐️.\n\n"
                "Нажмите кнопку ниже для оплаты:",
                reply_markup=markup
            )
            
        case "layout-bonus":
            x = f"{settings.TG_URL}?start={callback.from_user.id}"
            # u=await User.get_by_idd(callback.from_user.id)
            # await Ref.update_per_id(user_id=u, referrer_id=x)
            await callback.message.answer(f"💸 Ваша реферальная ссылка:\n {x}\n\nОтправь другу и, когда он активирует бота, то ты получишь 2 расклада и 3 личных предсказания бесплатно!")
        case "layout-daily":
            invoice_link = await bot.create_invoice_link(
            title=f"🔮 Оплата {count} предсказания",
            description=f"▶️ Назначение: 🔮 {count} предсказание.\n\n"
                        "Если возникнут вопросы — пишите @nina5654",
            prices=[LabeledPrice(label=f"{count} предсказание", amount=amount)],
            provider_token="",  # Оставляем пустым для Telegram Stars
            payload=f"layout_{count}",
            currency="XTR"
        )
            
            markup = types.InlineKeyboardMarkup(
            inline_keyboard=[
                [types.InlineKeyboardButton(text="💫 Оплатить звёздами", url=invoice_link)]
            ]
        )

            await callback.message.answer(
                f"Вы выбрали {count} предсказание за {amount} ⭐️.\n\n"
                "Нажмите кнопку ниже для оплаты:",
                reply_markup=markup
            )
            



# Обработка успешной оплаты
@r.pre_checkout_query()
async def successful_payment(pre_checkout: PreCheckoutQuery, bot: Bot):
    user_id = pre_checkout.from_user.id  # ID пользователя, который оплатил
    
    bot_logger.info(f'Получен сигнал об оплате от пользователя {user_id} {pre_checkout} ')
    
    if pre_checkout.invoice_payload.startswith('layout'):
        await bot.answer_pre_checkout_query(
            pre_checkout_query_id = pre_checkout.id,
            ok=True
        )
    else:
        await bot.answer_pre_checkout_query(
            pre_checkout_query_id = pre_checkout.id,
            ok=False,
            error_message='Неверный заказ'
        )
    
@r.message(F.successful_payment)
async def succesfull_payment(message: Message):
    payment = message.successful_payment
    charge_id = payment.telegram_payment_charge_id
    payload = payment.invoice_payload
    
    bot_logger.info(
        f"Получен оплаченный счёт: {charge_id} \n{payload}"
    )
    
    if payload.startswith("layout_"):
        count = int(payload.split("_")[1])
        from models import User
        await User.change_limit(uid=message.from_user.id, action='add', count=count)
        await message.answer(
            text = f"✅ Спасибо за оплату! Вы получили {count} расклад(ов).",
        )
    elif payload.startswith("layout_daily_"):
        count = int(payload.split("_")[2])
        from models import User
        user = await User.get_by_id(message.from_user.id)
        await User.update(id=user.id, limit_daily=user.limit_daily + count)
        await message.answer(
            text = f"✅ Спасибо за оплату! Вы получили {count} послание.",
        )
    else:
        await message.answer("Что-то пошло не так с оплатой. Напишите поддержку!")


    # # Подтверждаем успешную оплату
    # await message.send_message(
    #     user_id,
    #     "Ваша оплата прошла успешно. Приятного дня! 🔮"
    # )