from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr
from app.schemas.auth import UserOut

class BoardCreate(BaseModel):
    title: str
    description: Optional[str] = None

class BoardUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None

class BoardInviteIn(BaseModel):
    email: EmailStr

class BoardInvitationOut(BaseModel):
    id: str
    email: str
    status: str
    invited_by: Optional[str] = None
    created_at: datetime

class BoardOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    owner: UserOut
    members: List[UserOut] = []
    invitations: List[BoardInvitationOut] = []
    created_at: datetime
