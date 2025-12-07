'''import datetime
import json
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, TelegramObject
from settings.config import settings
from models.user import User
from schemas.user import UserPD
from settings.logger import bot_logger


class StateControlMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any],
    ):
        state: FSMContext | None = data.get("state")
        if state:
            state_data = (
                await state.get_data()
            )  # Любой state = Redis. Т.к. мы так настроили Storage

        if "user_data" not in state_data:
            user: User | None = await User.get(user_id=event.from_user.id)

            if user is None:
                user = await User.add(
                    user_id=event.from_user.id,
                    user_name=event.from_user.full_name,
                )
                bot_logger.info("Новый пользователь добавлен в БД:")

            user_data = dict(UserPD.model_validate(user))
            state_data.update({"user_data": user_data})
            await state.update_data(state_data)

        if "last_update" not in state_data:  # Есть ли у нас в данных Redis last_update
            last_update = datetime.datetime.now().strftime(settings.TIMEFORMAT)
            await state.update_data({"last_update": last_update})

        elif (
            datetime.datetime.now()
            > datetime.datetime.strptime(state_data["last_update"], settings.TIMEFORMAT)
            + settings.UPDATE_TIME
        ):
            # Последнее обновление данных(новое, текущее)
            last_update = datetime.datetime.now().strftime(settings.TIMEFORMAT)

            # Получаем пользователя из БД и валидируем его
            user: User = await User.get(user_id=event.from_user.id)
            current_user_data = dict(UserPD.model_validate(user))

            # Смотрим не было ли изменений со стороны Redis
            if state_data["user_data"] != current_user_data:
                bot_logger.info(
                    f"Были изменения в user_data\n Было[БД]: {current_user_data}\nСтало[Redis]: {state_data['user_data']}"
                )
                # Обновляем данные в БД на основе Redis информации
                # await User.update(**dict(UserPD(**state_data['user_data'])))
                await User.update(
                    event.from_user.id, **state_data["user_data"]
                )  # Можно сделать и так, но данные не будут провалидированы что плохо
                
                current_user_data = state_data[
                    "user_data"
                ]  # После изменний в БД заменяем данных бд на данные из redis(актуальные)

            await state.update_data(
                {"user_data": current_user_data, "last_update": last_update}
            )

        print(f"{await state.get_data()=}")
        return await handler(event, data)
'''