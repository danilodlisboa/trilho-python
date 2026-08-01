import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_register_user(async_client: AsyncClient):
    payload = {
        "name": "Test User",
        "email": "testuser@trilho.com",
        "password": "password123"
    }
    response = await async_client.post("/api/v1/auth/register", json=payload)
    assert response.status_code in [201, 400]
    if response.status_code == 201:
        data = response.json()
        assert data["email"] == "testuser@trilho.com"

@pytest.mark.asyncio
async def test_login_user(async_client: AsyncClient):
    # Ensure user exists
    reg_payload = {
        "name": "Login User",
        "email": "loginuser@trilho.com",
        "password": "password123"
    }
    await async_client.post("/api/v1/auth/register", json=reg_payload)

    login_payload = {
        "username": "loginuser@trilho.com",
        "password": "password123"
    }
    response = await async_client.post("/api/v1/auth/login", data=login_payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
