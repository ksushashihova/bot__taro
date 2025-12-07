from asyncio import AbstractEventLoop, get_event_loop
from datetime import timedelta
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from tools.api.tuna import TunaClient

EventLoop = AbstractEventLoop
class Settings(BaseSettings):
    TUNA_API: str
    TUNA_ENABLE: bool = True
    TUNA_AUTH_TOKEN:str
    WEBAPP_URL: str | None
    WEBAPP_HOST: str
    WEBAPP_PORT: int

    # Database
    DATABASE_HOST: str
    DATABASE_PORT: int
    DATABASE_USER: str
    DATABASE_PASSWORD: str
    DATABASE_NAME: str

    # DATABASE_SQLITE: str = 'sqlite:///db.sqlite3'
    # DATABASE_ASYNC_SQLITE: str = 'sqlite+aiosqlite:///db.sqlite3'

    TG_API: str
    TG_URL: str

    GPT_TOKEN: str

    PROXY_LOGIN: str
    PROXY_PASS: str
    PROXY_IP: str
    PROXY_PORT: int
    PROXY_TYPE: str

    ROOT_PATH: Path = Path(__file__).parent.parent
    DATA_PATH: Path = Path(__file__).parent.parent / "data"
    PHOTO_PATH: Path = DATA_PATH / "img.png"
    PHOTO_PATHH: Path = DATA_PATH / "img1.png"
    PHOTO_PATHHH: Path = DATA_PATH / "img2.png"
    TARO_PATH: Path = Path(__file__).parent.parent / "data" / "taro"

    TIMEFORMAT: str = "%d.%m.%Y %H:%M:%S"
    UPDATE_TIME: timedelta = timedelta(minutes=1, seconds=30)

    LEN_TEXT_LIMIT: int = 10

    # Other
    CREATOR_NAME: str

    model_config = SettingsConfigDict(
        env_file=ROOT_PATH / ".env", env_file_encoding="utf-8"
    )

    def get_webapp_url(self):
        
        tuna_manager = TunaClient(self.TUNA_API)
        if bool(self.TUNA_ENABLE):
            if self.WEBAPP_URL != None:
                return self.WEBAPP_URL
            else:
                tuna_manager.sync_fetch_tunnels()
                self.WEBAPP_URL = tuna_manager.get_public_urls(self.WEBAPP_PORT)[0]
                print(f"Используется ссылка(Tuna): {self.WEBAPP_URL}")
        elif not self.WEBAPP_URL == None:
            self.WEBAPP_URL = f"https://{self.WEBAPP_HOST}:{self.WEBAPP_PORT}"
            print(f"Используется дефолтная настройка(без Tuna) на основе .env: {self.WEBAPP_URL}")
        return self.WEBAPP_URL

    def get_db_url(self):
        return f"postgresql://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"

    def get_async_db_url(self):
        return f"postgresql+asyncpg://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"


settings = Settings()
