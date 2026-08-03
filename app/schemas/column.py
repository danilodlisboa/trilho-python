from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class ColumnCreate(BaseModel):
    board_id: str
    title: str

class ColumnUpdate(BaseModel):
    title: Optional[str] = None
    order: Optional[int] = None

class ColumnMove(BaseModel):
    new_order: int

class ColumnOut(BaseModel):
    id: str
    board_id: str
    title: str
    order: int
    created_at: datetime
