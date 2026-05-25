from typing import Optional
from sqlmodel import SQLModel, Field


class SpiritualItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    name: str
    user_id: int