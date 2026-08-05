from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from app.models.custom_field import CustomFieldType


class CustomFieldCreate(BaseModel):
    board_id: str
    name: str = Field(..., min_length=1, max_length=100)
    field_type: CustomFieldType
    options: List[str] = Field(default_factory=list)
    is_default: bool = False
    default_value: Optional[str] = None


class CustomFieldDefaultUpdate(BaseModel):
    is_default: bool
    default_value: Optional[str] = None


class CustomFieldResponse(BaseModel):
    id: str
    board_id: str
    name: str
    field_type: CustomFieldType
    options: List[str] = Field(default_factory=list)
    is_default: bool = False
    default_value: Optional[str] = None
    created_at: datetime


class CustomFieldValueSchema(BaseModel):
    field_id: str
    name: str
    field_type: CustomFieldType
    value: Optional[str] = None
    options: List[str] = Field(default_factory=list)
