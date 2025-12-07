

from pathlib import Path
from aiogram.types import FSInputFile
from pydantic import BaseModel, ConfigDict, Field, field_validator

from settings.config import settings

# Базовая модель
class TaroCard(BaseModel):
    type: str
    id: int
    name: str
    meaning: str
    desc: str = Field(..., min_length=10)
    photo: str
    model_config = ConfigDict(from_attributes=True)
    
class TaroCardTG(TaroCard):
    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)
    @field_validator('photo', mode='before')
    @classmethod
    def photo_validate(cls, value):
        if isinstance(value, str):
            value = FSInputFile(settings.DATA_PATH /"taro"/ value)
        return value
    
    
class TaroCardWeb(TaroCard):
    @field_validator('photo', mode='before')
    @classmethod
    def photo_validate(cls, value):
        value = str(Path("taro")/value)
        return value