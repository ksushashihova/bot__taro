from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.templating import Jinja2Templates
from app.dependends import get_templates

from models.user import User
from tools.ai.natal import AiNatalChart
from fastapi.responses import JSONResponse
r = APIRouter(prefix="/webapp", tags=["WebApp"])

# GET: Показать форму профиля


@r.get("/profile/{user_id}")
async def get_profile(
    request: Request,
    user_id: int,
    templates: Jinja2Templates = Depends(get_templates)
):
    user = await User.get(user_id=user_id)
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    return templates.TemplateResponse(
        "profile/index.html",
        context={"request": request, "profile": user, "success": False}
    )

@r.post("/profile/{user_id}")
async def save_profile(
    request: Request,
    user_id: int,
):
    form = await request.form()
    user_name = form.get("user_name")
    birth_year = int(form.get("birth_year") or 0)
    birth_month = int(form.get("birth_month") or 0)
    birth_day = int(form.get("birth_day") or 0)
    birth_hour = form.get("birth_hour")
    birth_minute = form.get("birth_minute")
    city = form.get("city")

    birth_hour = int(birth_hour) if birth_hour and birth_hour.isdigit() else None
    birth_minute = int(birth_minute) if birth_minute and birth_minute.isdigit() else None

    await User.update(
        id=user_id,
        user_name=user_name,
        birth_year=birth_year,
        birth_month=birth_month,
        birth_day=birth_day,
        birth_hour=birth_hour,
        birth_minute=birth_minute,
        city=city,
        natal_full_text=None
       
    )
    user = await User.get(user_id=user_id)


    return JSONResponse({"success": True})

    
   

# Страница натальной карты
def get_zodiac_sign(day: int, month: int) -> str:
    # Простая функция вычисления знака зодиака по дате рождения
    if (month == 12 and day >= 22) or (month == 1 and day <= 19):
        return "Козерог"
    elif (month == 1 and day >= 20) or (month == 2 and day <= 18):
        return "Водолей"
    elif (month == 2 and day >= 19) or (month == 3 and day <= 20):
        return "Рыбы"
    elif (month == 3 and day >= 21) or (month == 4 and day <= 19):
        return "Овен"
    elif (month == 4 and day >= 20) or (month == 5 and day <= 20):
        return "Телец"
    elif (month == 5 and day >= 21) or (month == 6 and day <= 20):
        return "Близнецы"
    elif (month == 6 and day >= 21) or (month == 7 and day <= 22):
        return "Рак"
    elif (month == 7 and day >= 23) or (month == 8 and day <= 22):
        return "Лев"
    elif (month == 8 and day >= 23) or (month == 9 and day <= 22):
        return "Дева"
    elif (month == 9 and day >= 23) or (month == 10 and day <= 22):
        return "Весы"
    elif (month == 10 and day >= 23) or (month == 11 and day <= 21):
        return "Скорпион"
    elif (month == 11 and day >= 22) or (month == 12 and day <= 21):
        return "Стрелец"
    else:
        return "Неизвестно"

@r.get("/natal/{user_id}")
async def natal_chart_web(request: Request, user_id: int, templates: Jinja2Templates = Depends(get_templates)):
    user = await User.get(user_id=user_id)
    if not user:
        raise HTTPException(404, "Пользователь не найден")

    if user.zodiac is None and user.birth_day and user.birth_month:
        await User.update(id=user_id, zodiac=get_zodiac_sign(user.birth_day, user.birth_month))

    return templates.TemplateResponse(
        "natal/index.html",
        context={
            "request": request,
            "profile": user,
            "natal_text": user.natal_full_text or "",  # никаких генераций тут
        },
    )
@r.post("/natal/{user_id}/generate")
async def generate_natal_api(request: Request, user_id: int):
    try:
        user = await User.get(user_id=user_id)
        if not user:
            return JSONResponse({"success": False, "error": "not_found"}, status_code=404)
        if not (user.birth_day and user.birth_month and user.birth_year):
            return JSONResponse({"success": False, "error": "bad_input"}, status_code=400)

        # 1) списываем лимит (атомно)
        try:
            new_left = await User.change_limit_natal(uid=user_id, action="dec", count=1)
        except Exception as e:
            # ошибка БД
            return JSONResponse({"success": False, "error": "db_error", "details": str(e)}, status_code=500)

        if new_left is None:
            return JSONResponse({"success": False, "error": "no_limit"}, status_code=402)

        # 2) генерация
        try:
            zodiac = user.zodiac or get_zodiac_sign(user.birth_day, user.birth_month)
            user_data = {
                "zodiac": zodiac,
                "birth_day": f"{user.birth_day}.{user.birth_month}.{user.birth_year}",
                "birth_hour": user.birth_hour,
                "birth_minute": user.birth_minute,
                "city": user.city,
                "natal_data": getattr(user, "natal_data", None),
            }
            natal_ai = AiNatalChart(ai="openai", model="gpt-3.5-turbo")
            resp = await natal_ai.answer(user_data)
            natal_text = (resp.get("text") or "").strip()
            if not natal_text:
                raise RuntimeError("empty_text")
        except Exception as e:
            # 3) рефанд при фейле генерации
            await User.change_limit_natal(uid=user_id, action="add", count=1)
            return JSONResponse({"success": False, "error": "gen_failed", "details": str(e)}, status_code=500)

        # 4) сохраняем
        await User.update(id=user_id, natal_full_text=natal_text)
        return JSONResponse({"success": True, "text": natal_text, "left": new_left})

    except Exception as e:
        # непредвиденное — всё равно JSON
        return JSONResponse({"success": False, "error": "unknown", "details": str(e)}, status_code=500)
