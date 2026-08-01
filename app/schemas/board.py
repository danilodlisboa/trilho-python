from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from app.schemas.auth import UserOut

class BoardCreate(BaseModel):
    title: str
    description: Optional[str] = None

class BoardUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None

class BoardOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    owner: UserOut
    members: List[UserOut] = []
    created_at: datetime
