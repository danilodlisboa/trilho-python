import pytest
from httpx import AsyncClient


async def setup_custom_field_environment(async_client: AsyncClient, email: str = "customfieldtester@trilho.com"):
    """Helper to register user, log in, create board, column, and card."""
    await async_client.post("/api/v1/auth/register", json={
        "name": "Custom Field Tester",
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
        "title": "Custom Field Board",
        "description": "Testing custom fields"
    }, headers=headers)
    board_id = board_res.json()["id"]

    col_res = await async_client.post("/api/v1/columns/", json={
        "board_id": board_id,
        "title": "In Progress"
    }, headers=headers)
    column_id = col_res.json()["id"]

    card_res = await async_client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": column_id,
        "title": "Task with Custom Fields"
    }, headers=headers)
    card_id = card_res.json()["id"]

    return headers, board_id, column_id, card_id


@pytest.mark.asyncio
async def test_create_and_list_custom_fields(async_client: AsyncClient):
    headers, _, _, _ = await setup_custom_field_environment(async_client, "cf_list@trilho.com")

    # Create text custom field
    res_text = await async_client.post("/api/v1/custom-fields", json={
        "name": "Sprint",
        "field_type": "text"
    }, headers=headers)
    assert res_text.status_code == 201
    assert res_text.json()["name"] == "Sprint"
    assert res_text.json()["field_type"] == "text"

    # Create select custom field with options
    res_select = await async_client.post("/api/v1/custom-fields", json={
        "name": "Environment",
        "field_type": "select",
        "options": ["Dev", "Staging", "Prod"]
    }, headers=headers)
    assert res_select.status_code == 201
    assert res_select.json()["options"] == ["Dev", "Staging", "Prod"]

    # List custom fields
    res_list = await async_client.get("/api/v1/custom-fields", headers=headers)
    assert res_list.status_code == 200
    fields = res_list.json()
    assert len(fields) == 2
    names = [f["name"] for f in fields]
    assert "Sprint" in names
    assert "Environment" in names


@pytest.mark.asyncio
async def test_attach_and_detach_custom_field_to_card(async_client: AsyncClient):
    headers, _, _, card_id = await setup_custom_field_environment(async_client, "cf_attach@trilho.com")

    # Create custom field
    cf_res = await async_client.post("/api/v1/custom-fields", json={
        "name": "Story Points",
        "field_type": "number"
    }, headers=headers)
    field_id = cf_res.json()["id"]

    # Attach custom field to card
    attach_res = await async_client.post(f"/api/v1/custom-fields/cards/{card_id}/attach/{field_id}", headers=headers)
    assert attach_res.status_code == 200
    card_cfs = attach_res.json()
    assert len(card_cfs) == 1
    assert card_cfs[0]["name"] == "Story Points"
    assert card_cfs[0]["field_type"] == "number"

    # Detach custom field from card
    detach_res = await async_client.delete(f"/api/v1/custom-fields/cards/{card_id}/detach/{field_id}", headers=headers)
    assert detach_res.status_code == 200
    assert len(detach_res.json()) == 0
