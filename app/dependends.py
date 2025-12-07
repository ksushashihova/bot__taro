from fastapi.templating import Jinja2Templates
from settings.config import settings

async def get_templates():
    template = Jinja2Templates(settings.ROOT_PATH / "web_src" / "templates")
    return template