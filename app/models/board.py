import uuid
from datetime import datetime, timezone
from typing import List, Optional
from beanie import Document, Link, PydanticObjectId
from pydantic import BaseModel, Field
from app.models.user import User

class BoardInvitation(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    status: str = "pending"  # "pending", "accepted", "declined"
    invited_by: Optional[str] = None  # User ID string of inviter
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Board(Document):
    title: str
    description: Optional[str] = None
    owner_id: Link[User]
    member_ids: List[Link[User]] = Field(default_factory=list)
    invitations: List[BoardInvitation] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "boards"
