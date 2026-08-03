import pytest
from httpx import AsyncClient

async def setup_board_with_columns(async_client: AsyncClient, email: str = "columntester@trilho.com"):
    """Helper fixture creating user, board, and multiple columns."""
    await async_client.post("/api/v1/auth/register", json={
        "name": "Column Tester",
        "email": email,
        "password": "password123"
    })
    login_res = await async_client.post("/api/v1/auth/login", data={
        "username": email,
        "password": "password123"
    })
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    board_res = await async_client.post("/api/v1/boards/", json={
        "title": "Column Test Board",
        "description": "Testing column reordering"
    }, headers=headers)
    board_id = board_res.json()["id"]

    col1 = await async_client.post("/api/v1/columns/", json={"board_id": board_id, "title": "To Do"}, headers=headers)
    col2 = await async_client.post("/api/v1/columns/", json={"board_id": board_id, "title": "In Progress"}, headers=headers)
    col3 = await async_client.post("/api/v1/columns/", json={"board_id": board_id, "title": "Done"}, headers=headers)

    return headers, board_id, [col1.json()["id"], col2.json()["id"], col3.json()["id"]]

@pytest.mark.asyncio
async def test_create_and_update_column(async_client: AsyncClient):
    headers, board_id, col_ids = await setup_board_with_columns(async_client, "create_col@trilho.com")

    # 1. Create a new column
    res = await async_client.post("/api/v1/columns/", json={
        "board_id": board_id,
        "title": "In Review"
    }, headers=headers)
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "In Review"
    assert data["order"] == 3

    col_id = data["id"]

    # 2. Update column title
    upd_res = await async_client.put(f"/api/v1/columns/{col_id}", json={
        "title": "Code Review"
    }, headers=headers)
    assert upd_res.status_code == 200
    assert upd_res.json()["title"] == "Code Review"

@pytest.mark.asyncio
async def test_move_column_order(async_client: AsyncClient):
    headers, board_id, col_ids = await setup_board_with_columns(async_client, "move_col@trilho.com")
    col1_id, col2_id, col3_id = col_ids

    # Move 'Done' (col3, initial order 2) to the front (order 0)
    move_res = await async_client.patch(f"/api/v1/columns/{col3_id}/move", json={
        "new_order": 0
    }, headers=headers)
    assert move_res.status_code == 200
    assert move_res.json()["order"] == 0

@pytest.mark.asyncio
async def test_delete_column(async_client: AsyncClient):
    headers, board_id, col_ids = await setup_board_with_columns(async_client, "delete_col@trilho.com")
    target_id = col_ids[0]

    del_res = await async_client.delete(f"/api/v1/columns/{target_id}", headers=headers)
    assert del_res.status_code == 204
