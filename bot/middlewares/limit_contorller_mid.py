'''
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, TelegramObject, User
from settings.config import settings
from bot.keyboards.keyboard import get_tariffs
from bot.state.state import Vopros_await



class LimitControllerMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any],
    ):
        state: FSMContext = data.get('state')
        state_data = await state.get_data()
        current_state = await state.get_state()

        if isinstance(event, Message):
            text = event.text
        else:
            text = event.message.text
        print(len(text))
        print(settings.LEN_TEXT_LIMIT)


        # Проверка на длинный текст
        if current_state in [Vopros_await.vopros, ...] and len(text) > settings.LEN_TEXT_LIMIT:
            if state_data['user_data']['limit'] > 0:
                state_data['user_data']['limit'] -= 1
                await state.update_data(state_data)  # Обновляем данные состояния

            else:
                await event.answer(
                    "🪄 У вас закончились бесплатные попытки, вы можете пополнить их:\n\n",
                    reply_markup=get_tariffs(),
                )

        # Передаем обновленный лимит в data
        data['limit'] = state_data['user_data']['limit']
        return await handler(event, data)


class Limit_daily_ControllerMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any],
    ):
        state: FSMContext = data.get('state')
        state_data = await state.get_data()
        current_state = await state.get_state()

        if isinstance(event, Message):
            text = event.text
        else:
            text = event.message.text

        # Проверка на длинный текст
        if current_state in [Vopros_await.vopros, ...] and len(text) > settings.LEN_TEXT_LIMIT:
            if state_data['user_data']['limit_daily'] > 0:
                state_data['user_data']['limit_daily'] -= 1
                await state.update_data(state_data)  # Обновляем данные состояния

            else:
                await event.answer(
                    "🪄 У вас закончились бесплатные попытки, вы можете пополнить их:\n\n",
                    reply_markup=get_tariffs(),
                )
    

        # Передаем обновленный лимит в data
        data['limit_daily'] = state_data['user_data']['limit_daily']
        return await handler(event, data)

'''