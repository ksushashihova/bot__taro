
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import json
from aiogram import Bot
from app.dependends import get_templates
from bot.handlers.redis_client import redis
from models.user import User
from settings.config import settings

r = APIRouter(prefix="/partner", tags=["Партнер"])


bot_instance = Bot(token=settings.TG_API)

async def get_bot() -> Bot:
    return bot_instance
async def get_photo_url(bot: Bot, file_id: str) -> str | None:
    try:
        file = await bot.get_file(file_id)
        return f"https://api.telegram.org/file/bot{settings.TG_API}/{file.file_path}"
    except Exception as e:
        print("Ошибка получения file_path:", e)
        return None
class PartnerData(BaseModel):
    name: str
    birth_day: int
    birth_month: int
    birth_year: int


@r.get("/profile/{user_id}")
async def get_profile(
    request: Request,
    user_id: int,
    templates: Jinja2Templates = Depends(get_templates),
    bot: Bot = Depends(get_bot)  # нужно inject бота сюда
):
    print(33)
    data_json = await redis.get(f"partner_data:{user_id}")
    if not data_json:
        # например, возвращаем пустой профиль или ошибку
        partner_data = None
    else:
        partner_data = json.loads(data_json.decode())
    file_id = await redis.get(f"partner_photo_file_id:{user_id}")
    photo_url = None
    if file_id:
        file_id = file_id.decode()
        photo_url = await get_photo_url(bot, file_id)

    return templates.TemplateResponse(
        "partner/index.html",
        context={
            "request": request,
            "partner_photo_url": photo_url,
            "partner": partner_data,  # если нужно
            "user_id": user_id
        },
    )

@r.post("/save/{user_id}")
async def save_partner_data(user_id: int, data: PartnerData):
    key = f"partner_data:{user_id}"
    await redis.set(key, data.json(), ex=300)  # сутки в секундах
    return JSONResponse({"success": True, "message": "Данные второй половинки сохранены"})


