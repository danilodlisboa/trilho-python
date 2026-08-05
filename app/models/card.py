import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from beanie import Document, Link
from pydantic import BaseModel, Field
from app.models.board import Board
from app.models.column import Column
from app.models.custom_field import CustomFieldValue
from app.models.user import User

class PriorityEnum(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class ChecklistItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    text: str
    completed: bool = False

class Card(Document):
    column_id: Link[Column]
    board_id: Link[Board]
    title: str
    description: Optional[str] = None
    priority: PriorityEnum = PriorityEnum.MEDIUM
    due_date: Optional[datetime] = None
    assignee_id: Optional[Link[User]] = None
    checklist: List[ChecklistItem] = Field(default_factory=list)
    custom_fields: List[CustomFieldValue] = Field(default_factory=list)
    order: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "cards"
