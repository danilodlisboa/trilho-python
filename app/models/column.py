from datetime import datetime, timezone
from beanie import Document, Link
from pydantic import Field
from app.models.board import Board

class Column(Document):
    board_id: Link[Board]
    title: str
    order: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "columns"
