import base64
import io
from abc import ABC, abstractmethod

import httpx
import openai
from PIL import Image
from settings.config import settings


class AiBaseModel(ABC):
    system_parameters = "Что делает бот"  # Системные параметры
    image_size_limit = [1024, 1024]  # максимальное разрешение изображения
    n = 1  # Количество повторных запросов в одном
    max_tokens = 3000
    timeout=15  # Таймаут запроса в секундах


    def __init__(self, ai: str, model: str = ""):
        self.ai = ai

        try:
            match ai:
                case "openai":
                    self.client = openai.AsyncOpenAI(
                        api_key=settings.GPT_TOKEN,
                        http_client=httpx.AsyncClient(
                            proxy=f"http://{settings.PROXY_LOGIN}:{settings.PROXY_PASS}@{settings.PROXY_IP}:{settings.PROXY_PORT}"
                        ),
                    )
                    print("Created openai model")
                    self.model = model                
                case "local":
                    ...
                    print("Created LocalAI model")
                    
        except Exception as e:
            print(f"Ошибка при запуске ИИ-модели, модель недоступна. Причина: {e}")

    def encode_image(self, image_path):
        with Image.open(image_path) as img:
            img.thumbnail(
                self.image_size_limit
            )  # Изменяет размер изображения, сохраняя пропорции

            buffered = io.BytesIO()
            img.save(buffered, format=img.format)

            return base64.b64encode(buffered.getvalue()).decode("utf-8")

    @abstractmethod
    async def answer(self, *args):
        pass