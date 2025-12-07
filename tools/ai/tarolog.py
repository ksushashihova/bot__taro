from models.taro import TaroCard
from settings.database import connection
from tools.ai.base import AiBaseModel
from aiogram.types import Message, message

from sqlalchemy import select, func


class AiTarolog(AiBaseModel):
    system_parameters = """
    Ты гадалка и даешь ответ на вопрос, беря за основу значение выбранной карты. Пиши просто и понятно, как настоящая ясновидящая. Но в шуточной форме. 
    """

    def __init__(self, ai, model=""):
        super().__init__(ai, model)

    async def answer(
        self, text: str, cards: list[TaroCard], conversations: list[dict] = []
    ) -> dict[str, str]:
        card_descriptions = "\n".join(
            f"Карта: {card.name}\nПоложение: {card.type}\nЗначение: {card.meaning}"
            for card in cards
        )

        messages = [
            {"role": "system", "content": self.system_parameters},
            *conversations,
            {"role": "user", "content": f"{text}\nКарты: \n{card_descriptions}"},
        ]

        completion = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            n=self.n,
            timeout=self.timeout,
            max_tokens=self.max_tokens,
        )

        result = completion.choices[0].message.content

        return {"text": result}
