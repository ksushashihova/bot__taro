from models.taro import TaroCard
from tools.ai.base import AiBaseModel

class AiPartner(AiBaseModel):
    system_parameters = """
    Ты — опытная гадалка и астролог.  
    По значению вытянутой карты, дате рождения (день, месяц, год, время, место) пользователя и его партнёра оцени их совместимость.  
    Скажи на «ты» кратко и конкретно, как это сочетается и какие шансы на гармонию.  
    Ответ — не больше 7 предложений, чтобы влезло в сообщение Telegram.


    """


    def __init__(self, ai, model=""):
        super().__init__(ai, model)

    async def answer(
        self,
        user_data: dict,        # данные юзера: дата, время, место
        partner_data: dict,     # данные партнёра
        cards: list[TaroCard] = [],  # необязательно, если нужна карта
        conversations: list[dict] = []
    ) -> dict[str, str]:
        
        user_info_text = (
            f"Данные пользователя: {user_data}\n"
            f"Данные второй половинки: {partner_data}\n"
        )
        
        card_descriptions = "\n".join(
            f"Карта: {card.name}\nПоложение: {card.type}\nЗначение: {card.meaning}"
            for card in cards
        ) if cards else ""
        
        prompt_text = f"{user_info_text}\n{card_descriptions}"

        messages = [
            {"role": "system", "content": self.system_parameters},
            *conversations,
            {"role": "user", "content": prompt_text},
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
