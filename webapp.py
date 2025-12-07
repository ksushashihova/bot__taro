
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import uvicorn
from app.routers.home import r as home_router
from app.routers.taro_game import r as tarogame_router
from settings.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.get_webapp_url()
    # Тут происходят события ДО запуска сайта
    print(f"Hosted at {settings.WEBAPP_URL}")

    yield

    # Тут происходят события ПОСЛЕ завержения работы сайта


app = FastAPI(lifespan=lifespan)

app.mount(
    "/static",
    StaticFiles(directory=settings.ROOT_PATH / "web_src" / "static"),
    name="static",
)

app.mount(
    "/data",
    StaticFiles(directory=settings.ROOT_PATH / "data"),
    name="data",
)

app.include_router(home_router)
app.include_router(tarogame_router)

if __name__ == "__main__":
    
    uvicorn.run("webapp:app", reload=True, port=settings.WEBAPP_PORT,host=settings.WEBAPP_HOST)
