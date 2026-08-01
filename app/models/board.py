from datetime import datetime, timezone
from typing import List, Optional
from beanie import Document, Link, PydanticObjectId
from pydantic import Field
from app.models.user import User

class Board(Document):
    title: str
    description: Optional[str] = None
    owner_id: Link[User]
    member_ids: List[Link[User]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "boards"
