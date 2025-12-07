from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, TelegramObject, User
from settings.config import settings
from bot.keyboards.keyboard import get_tariffs
from bot.state.state import Vopros_await
from tools.ai.tarolog import AiTarolog



class TarologAIMiddleware(BaseMiddleware):
    def __init__(self, ai: AiTarolog):
        self.taro_ai = ai
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any],
    ):
        data["taro_ai"] = self.taro_ai
        return await handler(event, data)