from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from beanie import Document, Link, PydanticObjectId
from pydantic import BaseModel, Field
from app.models.board import Board


class CustomFieldType(str, Enum):
    TEXT = "text"
    NUMBER = "number"
    SELECT = "select"


class CustomFieldDefinition(Document):
    board_id: Link[Board]
    name: str
    field_type: CustomFieldType
    options: List[str] = Field(default_factory=list)
    is_default: bool = False
    default_value: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "custom_field_definitions"


class CustomFieldValue(BaseModel):
    field_id: str
    name: str
    field_type: CustomFieldType
    value: Optional[str] = None
    options: List[str] = Field(default_factory=list)
