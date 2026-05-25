from typing import Optional
from sqlmodel import SQLModel, Field


class Todo(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    title: str
    todo_date: str
    completed: bool = False

    user_id: int