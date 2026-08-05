import pytest
from httpx import AsyncClient


async def get_web_client_with_board_card(async_client: AsyncClient, email: str = "custom_field_web@trilho.com"):
    """Helper setting up user session, board, column, and card via Web forms."""
    await async_client.post("/register", data={
        "name": "Web CF Tester",
        "email": email,
        "password": "password123"
    })
    await async_client.post("/login", data={
        "email": email,
        "password": "password123"
    })

    # Create Board
    create_board_res = await async_client.post("/board/create", data={
        "title": "CF Web Board",
        "description": "Board for custom field web tests"
    }, follow_redirects=True)
    board_id = str(create_board_res.url).split("/board/")[-1]

    # Create Column
    col_res = await async_client.post("/columns/create", data={
        "board_id": board_id,
        "title": "Testing Column"
    }, follow_redirects=True)
    assert col_res.status_code == 200

    # Get Card ID from board page
    board_page = await async_client.get(f"/board/{board_id}")
    # Create Card via REST API for exact ID
    token_res = await async_client.post("/api/v1/auth/login", data={"username": email, "password": "password123"})
    token = token_res.json()["access_token"]
    api_headers = {"Authorization": f"Bearer {token}"}

    cols = await async_client.get(f"/api/v1/columns/?board_id={board_id}", headers=api_headers)
    column_id = cols.json()[0]["id"]

    card_res = await async_client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": column_id,
        "title": "Web Card for Custom Fields"
    }, headers=api_headers)
    card_id = card_res.json()["id"]

    return async_client, board_id, card_id


@pytest.mark.asyncio
async def test_custom_fields_web_full_htmx_flow(async_client: AsyncClient):
    """Verifies complete Web HTMX lifecycle: Modal render, Field Creation, Attachment, Value Update & Detachment."""
    client, board_id, card_id = await get_web_client_with_board_card(async_client, "htmx_cf@trilho.com")

    # 1. GET Custom Fields Modal HTML
    modal_res = await client.get(f"/cards/{card_id}/custom-fields/modal")
    assert modal_res.status_code == 200
    assert "Custom Field Management" in modal_res.text
    assert "Create New Custom Field" in modal_res.text

    # 2. POST Create & Attach New Custom Field via Web HTMX form
    create_res = await client.post(f"/cards/{card_id}/custom-fields/create", data={
        "name": "Environment",
        "field_type": "select",
        "options": ["Dev", "Staging", "Prod"]
    }, headers={"HX-Request": "true"})
    assert create_res.status_code == 200
    assert "Environment" in create_res.text
    assert "<select" in create_res.text
    assert "Dev" in create_res.text
    assert "Staging" in create_res.text

    # Extract field_id from custom_field_ name attribute in modal HTML response
    import re
    field_id_match = re.search(r'name="custom_field_([a-f0-9]{24})"', create_res.text)
    assert field_id_match is not None
    field_id = field_id_match.group(1)

    # 3. POST Update Card saving custom field value
    update_res = await client.post(f"/cards/{card_id}/update", data={
        "title": "Web Card for Custom Fields",
        f"custom_field_{field_id}": "Staging"
    }, headers={"HX-Request": "true"})
    assert update_res.status_code == 200

    # Verify custom field value persisted in card detail modal and board view
    card_modal_res = await client.get(f"/cards/{card_id}/modal")
    assert card_modal_res.status_code == 200
    assert 'value="Staging"' in card_modal_res.text or 'selected' in card_modal_res.text

    board_view_res = await client.get(f"/board/{board_id}")
    assert board_view_res.status_code == 200
    assert "Environment:" in board_view_res.text
    assert "Staging" in board_view_res.text

    # 4. POST Detach Custom Field from Card
    detach_res = await client.post(f"/cards/{card_id}/custom-fields/detach/{field_id}", headers={"HX-Request": "true"})
    assert detach_res.status_code == 200
    assert f"custom_field_{field_id}" not in detach_res.text


@pytest.mark.asyncio
async def test_create_text_custom_field_web(async_client: AsyncClient):
    """Verifies creating a text custom field via Web HTMX form."""
    client, _, card_id = await get_web_client_with_board_card(async_client, "text_cf@trilho.com")

    create_res = await client.post(f"/cards/{card_id}/custom-fields/create", data={
        "name": "Sprint Goal",
        "field_type": "text"
    }, headers={"HX-Request": "true"})
    assert create_res.status_code == 200
    assert "Sprint Goal" in create_res.text
    assert 'placeholder="Enter text..."' in create_res.text

    import re
    field_id_match = re.search(r'name="custom_field_([a-f0-9]{24})"', create_res.text)
    assert field_id_match is not None
    field_id = field_id_match.group(1)

    detach_res = await client.post(f"/cards/{card_id}/custom-fields/detach/{field_id}", headers={"HX-Request": "true"})
    assert detach_res.status_code == 200
    assert f"custom_field_{field_id}" not in detach_res.text


@pytest.mark.asyncio
async def test_default_fields_web_modal_flow(async_client: AsyncClient):
    """Verifies Web HTMX default fields modal render and saving default field status."""
    client, board_id, card_id = await get_web_client_with_board_card(async_client, "default_web@trilho.com")

    # First create a custom field for this board via card modal
    await client.post(f"/cards/{card_id}/custom-fields/create", data={
        "name": "Sprint",
        "field_type": "text"
    }, headers={"HX-Request": "true"})

    # 1. GET Default Fields Modal HTML
    modal_res = await client.get(f"/board/{board_id}/default-fields/modal")
    assert modal_res.status_code == 200
    assert "Default Fields Management" in modal_res.text
    assert "Sprint" in modal_res.text

    import re
    field_id_match = re.search(r'name="is_default_([a-f0-9]{24})"', modal_res.text)
    assert field_id_match is not None
    field_id = field_id_match.group(1)

    # 2. POST Save Default Fields Form setting Sprint as Default with default value 'Sprint 42'
    save_res = await client.post(f"/board/{board_id}/default-fields/save", data={
        f"is_default_{field_id}": "on",
        f"default_value_{field_id}": "Sprint 42"
    }, headers={"HX-Request": "true"})
    assert save_res.status_code == 200
    assert "Default Fields" in save_res.text
    assert "Sprint 42" in save_res.text
