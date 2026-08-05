import asyncio
import sys
from app.core.config import settings
from app.core.database import init_db
from app.models.board import Board
from app.models.card import Card
from app.models.column import Column
from app.models.custom_field import CustomFieldDefinition
from app.models.user import User

async def run_clean(db_name: str | None = None):
    """Wipes all documents and collections from the specified Trilho MongoDB database."""
    target_db = db_name or settings.DATABASE_NAME
    await init_db(db_name=target_db)

    print(f"Cleaning Trilho MongoDB database '{target_db}'...")

    deleted_cards = await Card.delete_all()
    deleted_columns = await Column.delete_all()
    deleted_boards = await Board.delete_all()
    deleted_users = await User.delete_all()
    deleted_custom_fields = await CustomFieldDefinition.get_motor_collection().delete_many({})

    summary = {
        "status": "success",
        "message": f"Database '{target_db}' cleaned successfully",
        "database": target_db,
        "deleted": {
            "cards": deleted_cards.deleted_count if deleted_cards else 0,
            "columns": deleted_columns.deleted_count if deleted_columns else 0,
            "boards": deleted_boards.deleted_count if deleted_boards else 0,
            "users": deleted_users.deleted_count if deleted_users else 0,
            "custom_fields": deleted_custom_fields.deleted_count if deleted_custom_fields else 0,
        }
    }

    print(f"Cleanup complete for '{target_db}'! Removed: {summary['deleted']}")
    return summary

if __name__ == "__main__":
    db = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(run_clean(db_name=db))
