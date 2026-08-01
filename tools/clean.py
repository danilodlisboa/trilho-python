import asyncio
from app.core.database import init_db
from app.models.board import Board
from app.models.card import Card
from app.models.column import Column
from app.models.user import User

async def run_clean():
    """Wipes all documents and collections from the Trilho MongoDB database."""
    await init_db()

    print("Cleaning Trilho MongoDB database...")

    deleted_cards = await Card.delete_all()
    deleted_columns = await Column.delete_all()
    deleted_boards = await Board.delete_all()
    deleted_users = await User.delete_all()

    summary = {
        "status": "success",
        "message": "Database cleaned successfully",
        "deleted": {
            "cards": deleted_cards.deleted_count if deleted_cards else 0,
            "columns": deleted_columns.deleted_count if deleted_columns else 0,
            "boards": deleted_boards.deleted_count if deleted_boards else 0,
            "users": deleted_users.deleted_count if deleted_users else 0,
        }
    }
    
    print(f"Cleanup complete! Removed: {summary['deleted']}")
    return summary

if __name__ == "__main__":
    asyncio.run(run_clean())
