from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from app.models.card import PriorityEnum
from app.schemas.auth import UserOut

class ChecklistItemCreate(BaseModel):
    text: str

class ChecklistItemUpdate(BaseModel):
    text: Optional[str] = None
    completed: Optional[bool] = None

class ChecklistItemOut(BaseModel):
    id: str
    text: str
    completed: bool

class CardCreate(BaseModel):
    board_id: str
    column_id: str
    title: str
    description: Optional[str] = None
    priority: PriorityEnum = PriorityEnum.MEDIUM
    due_date: Optional[datetime] = None
    assignee_id: Optional[str] = None

class CardUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[PriorityEnum] = None
    due_date: Optional[datetime] = None
    assignee_id: Optional[str] = None

class CardMove(BaseModel):
    target_column_id: str
    new_order: int

class CardOut(BaseModel):
    id: str
    column_id: str
    board_id: str
    title: str
    description: Optional[str] = None
    priority: PriorityEnum
    due_date: Optional[datetime] = None
    assignee: Optional[UserOut] = None
    checklist: List[ChecklistItemOut] = []
    order: int
    created_at: datetime
