import random
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.templating import Jinja2Templates

from app.dependends import get_templates
from models.taro import TaroCard
from models.user import User
from schemas.taro import TaroCardWeb

r = APIRouter(prefix="/taro", tags=["Таро игра"])


@r.get("/")
async def homepage_taro():
    return {"message": "Это главная страница игры в таро"}


@r.get("/{user_id}")
async def taro_table(
    request: Request, user_id: int, templates: Jinja2Templates = Depends(get_templates)
):
    # Проверка с бд на наличие пользователя
    # if not await User.get(user_id=user_id):
    # return HTTPException(404, 'Неверный идентифиатор пользвателя')
    # taros = await TaroCard.get_all()

    all_cards = [TaroCardWeb.model_validate(card).model_dump() for card in await TaroCard.get_all()]
    random.shuffle(all_cards)
    cards = all_cards[:6]

    return templates.TemplateResponse(
        "/tarogame/index.html",
        context={
            "request": request,
            "message": f"Вы открыли стол с раскладами для {user_id} пользователя",
            "cards": cards,
        },
    )
