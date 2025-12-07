from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.keyboards.cb_data import TarifCB

start = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="🔮✨ Задать вопрос"),
            KeyboardButton(text="✨ Получить предсказание"),
        ],
        [KeyboardButton(text="💳 Оформить подписку")],
        [
            KeyboardButton(text="📖 Инструкция"),
            KeyboardButton(text="🌙 Личные услуги"),
        ],
    ],
    resize_keyboard=True,
    input_field_placeholder="Выберите пункт меню!",
)


message_lk = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="❤️‍🔥 Получить сейчас предсказание!", callback_data="now")],
        [InlineKeyboardButton(text="❤️ Хочу магию каждый день!", callback_data="every")],
        [InlineKeyboardButton(text="💔 Отключить ежедневную магию.", callback_data="off")],
    ]
)


def get_tariffs():
    kb_builder = InlineKeyboardBuilder()
    kb_builder.button(text="3 расклада - 50 ⭐", callback_data=TarifCB(title='layout', value=3, price=50, currency='XTR'))
    kb_builder.button(text="5 расклада - 70 ⭐", callback_data=TarifCB(title='layout', value=5, price=70, currency='XTR'))
    kb_builder.button(text="1 расклад - 20 ⭐", callback_data=TarifCB(title='layout', value=1, price=20, currency='XTR'))
    kb_builder.button(text="Получить одно предсказание - 10 ⭐", callback_data=TarifCB(title='layout-daily', value=1, price=10, currency='XTR'))
    kb_builder.button(text="Получить лимиты бесплатно", callback_data=TarifCB(title='layout-bonus', value=0, price=0, currency='None'))
    kb_builder.adjust(1) # Сколько кнопок в будет выводится
    # kb_builder.adjust(2, 1) # в 1 строчке будет 2 кнопке, во всех последующих 1
    return kb_builder.as_markup()
    
def pay_concrete(amount):
    builder = InlineKeyboardBuilder()
    builder.button(text=f"Оплатить {amount} ⭐", pay=True)
    builder.button(text="Отменить", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()