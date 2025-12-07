


from pydantic import BaseModel, ConfigDict


class UserPD(BaseModel):
    user_name: str|None
    limit: int
    limit_daily: int
    
    model_config = ConfigDict(from_attributes=True)