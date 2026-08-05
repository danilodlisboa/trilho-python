import pytest
from httpx import ASGITransport, AsyncClient
from app.core.database import init_db
from app.main import app

@pytest.fixture(autouse=True)
async def setup_test_database():
    """Initializes isolated MongoDB test database for test runs and clears collections."""
    await init_db(db_name="trilho_test_db")
    from app.models.user import User
    from app.models.board import Board
    from app.models.column import Column
    from app.models.card import Card
    from app.models.custom_field import CustomFieldDefinition

    await User.delete_all()
    await Board.delete_all()
    await Column.delete_all()
    await Card.delete_all()
    await CustomFieldDefinition.delete_all()
    yield

@pytest.fixture
async def async_client():
    """Returns an async HTTP test client for FastAPI routes."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
