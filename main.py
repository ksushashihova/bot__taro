import asyncio
from multiprocessing import Process
from settings.config import settings
import uvicorn

from bot_app import bot_startup


def bot_app():
    asyncio.run(bot_startup())


def webapp_start_up(autoreload=False):
    uvicorn.run(
        "webapp:app",
        forwarded_allow_ips="*",
        proxy_headers=True,
        host=settings.WEBAPP_HOST,
        port=settings.WEBAPP_PORT,
        reload=autoreload,
    )

if __name__ == "__main__":
    bot_process = Process(target=bot_app)
    webapp_process = Process(target=webapp_start_up)

    bot_process.start()
    print("Запускаю бота...")
    webapp_process.start()
    print("Запускаю веб-приложение...")

    bot_process.join()
    webapp_process.join()
    print("Работа сервисов завершена")
 

  