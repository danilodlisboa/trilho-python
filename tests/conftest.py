import pytest
from httpx import ASGITransport, AsyncClient
from app.core.database import init_db
from app.main import app

@pytest.fixture(autouse=True)
async def setup_test_database():
    """Initializes isolated MongoDB test database for test runs."""
    await init_db(db_name="trilho_test_db")
    yield

@pytest.fixture
async def async_client():
    """Returns an async HTTP test client for FastAPI routes."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
