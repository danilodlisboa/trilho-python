import certifi
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from app.models.board import Board
from app.models.card import Card
from app.models.column import Column
from app.models.custom_field import CustomFieldDefinition
from app.models.user import User

async def init_db(db_name: str | None = None):
    """Initializes the MongoDB Motor client and Beanie ODM with TLS CA certifi support."""
    target_db = db_name or settings.DATABASE_NAME
    
    client_kwargs = {}
    if "mongodb+srv://" in settings.MONGODB_URL or "ssl=true" in settings.MONGODB_URL.lower() or "tls=true" in settings.MONGODB_URL.lower():
        client_kwargs["tlsCAFile"] = certifi.where()

    client = AsyncIOMotorClient(settings.MONGODB_URL, **client_kwargs)
    await init_beanie(
        database=client[target_db],
        document_models=[
            User,
            Board,
            Column,
            Card,
            CustomFieldDefinition,
        ]
    )
