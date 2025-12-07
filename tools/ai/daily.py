from sqlalchemy import func, select

from models.taro import TaroCard
from settings.database import connection
from tools.ai.base import AiBaseModel


class AiDaily(AiBaseModel):
    system_parameters = """Ты — стервозная подружка, которая вытягивает карту Таро и бросает дерзкий, короткий комментарий-предсказание на день. Не лей воду, шути, подкалывай, отвечай максимум 2-3 короткими предложениями.
     В конце добавляй шуточный совет. Используй смайлики"""
    def __init__(self, ai, model=""):
        super().__init__(ai, model)

    @connection
    async def get_random_cards(self, session) -> list[TaroCard]:
        result = await session.execute(
            select(TaroCard).order_by(func.random()).limit(1)
        )
        return result.scalars().all()

    async def answer(self, text: str, conversations: list[dict]):
        cards = (
            await self.get_random_cards()
        )  # cards теперь всегда список из одной карты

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

        return {
            "text": result,
            "cards": [
                {
                    "name": card.name,
                    "type": card.type,
                    "meaning": card.meaning,
                    "photo": card.photo,
                }
                for card in cards
            ],
        }
