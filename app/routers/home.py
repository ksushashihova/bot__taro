

from fastapi import APIRouter, Depends
from fastapi.templating import Jinja2Templates

from app.dependends import get_templates


r = APIRouter(
    tags=['Домашняя страница']
)

@r.get('/')
async def home_page(templates: Jinja2Templates = Depends(get_templates)):
    return {'message': 'hello from home.py'}