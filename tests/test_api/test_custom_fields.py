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
    headers, board_id, _, _ = await setup_custom_field_environment(async_client, "cf_list@trilho.com")

    # Create text custom field
    res_text = await async_client.post("/api/v1/custom-fields", json={
        "board_id": board_id,
        "name": "Sprint",
        "field_type": "text"
    }, headers=headers)
    assert res_text.status_code == 201
    assert res_text.json()["name"] == "Sprint"
    assert res_text.json()["field_type"] == "text"
    assert res_text.json()["board_id"] == board_id

    # Create select custom field with options
    res_select = await async_client.post("/api/v1/custom-fields", json={
        "board_id": board_id,
        "name": "Environment",
        "field_type": "select",
        "options": ["Dev", "Staging", "Prod"]
    }, headers=headers)
    assert res_select.status_code == 201
    assert res_select.json()["options"] == ["Dev", "Staging", "Prod"]
    assert res_select.json()["board_id"] == board_id

    # List custom fields for board_id
    res_list = await async_client.get(f"/api/v1/custom-fields?board_id={board_id}", headers=headers)
    assert res_list.status_code == 200
    fields = res_list.json()
    assert len(fields) == 2
    names = [f["name"] for f in fields]
    assert "Sprint" in names
    assert "Environment" in names


@pytest.mark.asyncio
async def test_attach_and_detach_custom_field_to_card(async_client: AsyncClient):
    headers, board_id, _, card_id = await setup_custom_field_environment(async_client, "cf_attach@trilho.com")

    # Create custom field
    cf_res = await async_client.post("/api/v1/custom-fields", json={
        "board_id": board_id,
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


@pytest.mark.asyncio
async def test_cross_board_custom_field_isolation(async_client: AsyncClient):
    """Verifies that custom fields from Board A cannot be read or attached to Board B."""
    headers_a, board_a_id, _, card_a_id = await setup_custom_field_environment(async_client, "user_a@trilho.com")
    headers_b, board_b_id, _, card_b_id = await setup_custom_field_environment(async_client, "user_b@trilho.com")

    # User A creates custom field on Board A
    cf_a_res = await async_client.post("/api/v1/custom-fields", json={
        "board_id": board_a_id,
        "name": "Secret Board A Field",
        "field_type": "text"
    }, headers=headers_a)
    assert cf_a_res.status_code == 201
    field_a_id = cf_a_res.json()["id"]

    # User B attempts to list custom fields for Board A -> 403 Forbidden
    list_b_res = await async_client.get(f"/api/v1/custom-fields?board_id={board_a_id}", headers=headers_b)
    assert list_b_res.status_code == 403

    # User B attempts to attach Board A's field to Card B in Board B -> 400 Bad Request
    attach_b_res = await async_client.post(f"/api/v1/custom-fields/cards/{card_b_id}/attach/{field_a_id}", headers=headers_b)
    assert attach_b_res.status_code == 400
    assert "does not belong to this board" in attach_b_res.json()["detail"]


@pytest.mark.asyncio
async def test_default_custom_fields_and_auto_attachment(async_client: AsyncClient):
    """Verifies creating a default custom field, setting default value, and auto-attaching to new cards."""
    headers, board_id, column_id, _ = await setup_custom_field_environment(async_client, "default_cf@trilho.com")

    # Create custom field set as default with default value
    cf_res = await async_client.post("/api/v1/custom-fields", json={
        "board_id": board_id,
        "name": "Environment",
        "field_type": "select",
        "options": ["Dev", "Staging", "Prod"],
        "is_default": True,
        "default_value": "Staging"
    }, headers=headers)
    assert cf_res.status_code == 201
    field_id = cf_res.json()["id"]
    assert cf_res.json()["is_default"] is True
    assert cf_res.json()["default_value"] == "Staging"

    # Create a new card on this board
    new_card_res = await async_client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": column_id,
        "title": "Card with Auto Default Fields"
    }, headers=headers)
    assert new_card_res.status_code == 201
    card_data = new_card_res.json()
    assert len(card_data["custom_fields"]) == 1
    assert card_data["custom_fields"][0]["name"] == "Environment"
    assert card_data["custom_fields"][0]["value"] == "Staging"

    # Update default status via PATCH /api/v1/custom-fields/{field_id}/default
    patch_res = await async_client.patch(f"/api/v1/custom-fields/{field_id}/default", json={
        "is_default": False,
        "default_value": None
    }, headers=headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["is_default"] is False
