import json

from tools.ai.base import AiBaseModel


class AiNatalChart(AiBaseModel):
    system_parameters = """
    Ты опытный астролог. Объясни пользователю его натальную карту простыми словами, опираясь на данные ниже.
    Пиши на русском, избегай сложных терминов и воды. Стиль — дружелюбный, ободряющий.
    """
    max_tokens =  700

    async def answer(self, user_data: dict, conversations: list = []) -> dict:
        try:
            sign = user_data.get("zodiac", "неизвестен")
            date = user_data.get("birth_day", "неизвестна")
            birth_hour = user_data.get("birth_hour")
            birth_minute = user_data.get("birth_minute")
            city = user_data.get("city", "")
            natal_data = user_data.get("natal_data", {})

            birth_info = f"{date}"
            if birth_hour is not None and birth_minute is not None:
                birth_info += f", время: {birth_hour:02}:{birth_minute:02}"
            if city:
                birth_info += f", город: {city}"

            natal_data_str = json.dumps(natal_data, ensure_ascii=False) if natal_data else "Нет дополнительных данных"

            prompt = (
                    f"Ты — опытный астролог и эзотерик.\n"
                    f"Дата рождения: {birth_info}.\n"
                    f"Знак зодиака: {sign}.\n"
                    f"Натальная карта и данные:\n{natal_data_str}\n\n"
                    f"Сделай подробное, но лёгкое и понятное описание личности, основываясь на значениях из натальной карты и данных выше.\n"
                    f"Обязательно упоминай ключевые планеты, дома и аспекты, которые действительно есть в этих данных, но добавь и правдоподобные мистические факты, связанные с временем и местом рождения.\n"
                    f"Дай прогноз на год вперёд с акцентом на личную жизнь, карьеру и внутренний рост.\n"
                    f"Пиши дружелюбно, без сложных терминов, чтобы было интересно читать."
                )


            messages = [
                {"role": "system", "content": self.system_parameters},
                *conversations,
                {"role": "user", "content": prompt},
            ]

            completion = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                n=1,
                timeout=self.timeout,
                max_tokens=self.max_tokens,
            )
            text = completion.choices[0].message.content

            return {"text": text}

        except Exception as e:
            return {"text": f"Ошибка при генерации ответа: {e}"}
