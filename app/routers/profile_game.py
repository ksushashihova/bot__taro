from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates

from app.dependends import get_templates
from models.user import User

r = APIRouter(prefix="/patner", tags=["WebApp"])

# GET: Показать форму профиля


@r.get("/profile/{user_id}")
async def get_profile(
    request: Request, user_id: int, templates: Jinja2Templates = Depends(get_templates)
):
    user = await User.get(user_id=user_id)
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    return templates.TemplateResponse(
        "profile_patner/index.html",
        context={"request": request, "profile": user, "success": False},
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
    birth_minute = (
        int(birth_minute) if birth_minute and birth_minute.isdigit() else None
    )

    await User.update(
        id=user_id,
        user_name=user_name,
        birth_year=birth_year,
        birth_month=birth_month,
        birth_day=birth_day,
        birth_hour=birth_hour,
        birth_minute=birth_minute,
        city=city,
        natal_full_text=None,
    )
    user = await User.get(user_id=user_id)

    return JSONResponse({"success": True})
