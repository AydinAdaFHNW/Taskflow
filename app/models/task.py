from typing import Optional
from sqlmodel import SQLModel, Field


class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    title: str
    category: str
    priority: str
    due_date: str
    start_time: str
    end_time: str
    notes: str
    period: str
    completed: bool = False

    user_id: int