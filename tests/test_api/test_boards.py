import pytest
from httpx import AsyncClient

async def get_auth_headers(async_client: AsyncClient, email: str = "boardowner@trilho.com") -> dict:
    """Helper fixture creating user and returning Authorization header."""
    await async_client.post("/api/v1/auth/register", json={
        "name": "Board Owner",
        "email": email,
        "password": "password123"
    })
    res = await async_client.post("/api/v1/auth/login", data={
        "username": email,
        "password": "password123"
    })
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.mark.asyncio
async def test_add_board(async_client: AsyncClient):
    headers = await get_auth_headers(async_client, "add_board@trilho.com")
    payload = {
        "title": "New Project Board",
        "description": "Initial board description"
    }
    response = await async_client.post("/api/v1/boards/", json=payload, headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "New Project Board"
    assert data["description"] == "Initial board description"
    assert "id" in data

@pytest.mark.asyncio
async def test_edit_board(async_client: AsyncClient):
    headers = await get_auth_headers(async_client, "edit_board@trilho.com")
    # 1. Create Board
    create_res = await async_client.post("/api/v1/boards/", json={
        "title": "Old Board Title",
        "description": "Old description"
    }, headers=headers)
    board_id = create_res.json()["id"]

    # 2. Edit Board
    update_payload = {
        "title": "Updated Board Title",
        "description": "Updated description content"
    }
    update_res = await async_client.put(f"/api/v1/boards/{board_id}", json=update_payload, headers=headers)
    assert update_res.status_code == 200
    data = update_res.json()
    assert data["title"] == "Updated Board Title"
    assert data["description"] == "Updated description content"

@pytest.mark.asyncio
async def test_remove_board(async_client: AsyncClient):
    headers = await get_auth_headers(async_client, "remove_board@trilho.com")
    # 1. Create Board
    create_res = await async_client.post("/api/v1/boards/", json={
        "title": "Board To Delete",
        "description": "Will be deleted"
    }, headers=headers)
    board_id = create_res.json()["id"]

    # 2. Remove Board
    delete_res = await async_client.delete(f"/api/v1/boards/{board_id}", headers=headers)
    assert delete_res.status_code == 204

    # 3. Verify Board Is Removed
    get_res = await async_client.get(f"/api/v1/boards/{board_id}", headers=headers)
    assert get_res.status_code == 404
