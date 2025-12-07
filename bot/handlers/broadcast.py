import json
from redis.asyncio import Redis
from aiogram import Bot
from models.user import User  # Импортируй свою модель User

async def save_mail_to_redis(redis: Redis, text: str, photo: str | None):
    value = json.dumps({"text": text, "photo": photo})
    await redis.set("daily_mail", value)

async def get_mail_from_redis(redis: Redis):
    data = await redis.get("daily_mail")
    if not data:
        return None
    return json.loads(data)

async def scheduled_broadcast(bot: Bot, redis: Redis):
    mail = await get_mail_from_redis(redis)
    if not mail:
        print("Нет сообщения для рассылки")
        return

    users = await User.get_all_by_creterias(notify=True)
    sent, errors = 0, 0
    for user in users:
        try:
            if mail["photo"]:
                await bot.send_photo(user.user_id, mail["photo"], caption=mail["text"])
            else:
                await bot.send_message(user.user_id, mail["text"])
            sent += 1
        except Exception as e:
            print(f"Ошибка отправки {user.user_id}: {e}")
            errors += 1
    print(f"Рассылка завершена: {sent} отправлено, {errors} ошибок.")