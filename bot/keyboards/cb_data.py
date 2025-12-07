
from aiogram.filters.callback_data import CallbackData


class TarifCB(CallbackData, prefix='tarif'):
    title: str
    value: int
    price: float
    currency: str
    