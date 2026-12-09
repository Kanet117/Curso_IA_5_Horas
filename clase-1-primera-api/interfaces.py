from pydantic import BaseModel, Field


class Mensaje(BaseModel):
    phone: str = Field(min_length=1, max_length=40)
    message: str = Field(min_length=1, max_length=2000)
