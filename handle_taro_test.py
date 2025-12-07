

import asyncio

from models.taro import TaroCard
from schemas.taro import TaroCardWeb


async def test_card_schemas():
    card = await TaroCard.get(id=1)
    val = TaroCardWeb.model_validate(card)
    print(val)
    print(val.model_dump())

if __name__ == '__main__':
    asyncio.run(test_card_schemas())