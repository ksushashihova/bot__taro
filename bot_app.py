from bot.handlers.broadcast import scheduled_broadcast
from bot.handlers.handler import r as basic_router
from bot.handlers.tarif import r as tariff_router
from bot.handlers.taro import r as taro_router
from bot.handlers.daily import r as daily_router
from bot.handlers.admin import r as admin_router
from bot.handlers.admin import setup_admin_router

import asyncio

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from redis.asyncio import Redis
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from bot.middlewares.taro_mid import TarologAIMiddleware
from settings.config import settings
from settings.logger import bot_logger

from tools.ai.tarolog import AiTarolog

async def bot_startup():
    bot = Bot(
        token=settings.TG_API,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    
    redis = Redis.from_url('redis://redis:6379/0')
    storage = RedisStorage.from_url('redis://redis:6379/0')
    dp = Dispatcher(storage=storage)
    setup_admin_router(redis)

    dp.include_routers(tariff_router, basic_router, daily_router, taro_router,admin_router)
    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
    scheduler.add_job(
        scheduled_broadcast,
        "cron",
        hour=21, minute=18,
        args=[bot, redis]
    )
    scheduler.start()
    

    # Будет работать на кнопки на подобии "Перегенерировать ответ"
    
    # Создание ОБЩЕЙ модели и подключение её ко всем хендлерам
    taro_ai = AiTarolog(ai="openai", model="gpt-3.5-turbo")  # Или другую модель, если нужно
    taro_ai_middleware = TarologAIMiddleware(taro_ai)
    dp.message.middleware.register(taro_ai_middleware)
    dp.callback_query.middleware.register(taro_ai_middleware)
    
    
    
    await bot.delete_webhook(drop_pending_updates=True)
    bot_logger.info("Бот запущен")
  
    print("Bot statup")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(bot_startup())
