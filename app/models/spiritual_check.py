from typing import Optional
from sqlmodel import SQLModel, Field


class SpiritualCheck(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    item_id: int
    user_id: int

    year: int
    month: int
    day: int

    completed: bool = False