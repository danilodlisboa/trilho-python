import pytest
from httpx import AsyncClient

async def setup_board_and_column(async_client: AsyncClient, email: str = "cardtester@trilho.com"):
    """Helper fixture creating user, board, column and returning auth headers & IDs."""
    await async_client.post("/api/v1/auth/register", json={
        "name": "Card Tester",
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
        "title": "Card Test Board",
        "description": "Testing cards"
    }, headers=headers)
    board_id = board_res.json()["id"]

    col_res = await async_client.post("/api/v1/columns/", json={
        "board_id": board_id,
        "title": "Backlog"
    }, headers=headers)
    column_id = col_res.json()["id"]

    return headers, board_id, column_id

@pytest.mark.asyncio
async def test_add_card_main_props(async_client: AsyncClient):
    headers, board_id, column_id = await setup_board_and_column(async_client, "add_card@trilho.com")

    payload = {
        "board_id": board_id,
        "column_id": column_id,
        "title": "Implement Payment Gateway",
        "description": "Integrate Stripe API with webhooks",
        "priority": "high",
        "due_date": "2026-12-31T23:59:59"
    }
    response = await async_client.post("/api/v1/cards/", json=payload, headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Implement Payment Gateway"
    assert data["description"] == "Integrate Stripe API with webhooks"
    assert data["priority"] == "high"
    assert data["column_id"] == column_id
    assert "id" in data

@pytest.mark.asyncio
async def test_edit_card_main_props(async_client: AsyncClient):
    headers, board_id, column_id = await setup_board_and_column(async_client, "edit_card@trilho.com")

    # 1. Create card
    create_res = await async_client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": column_id,
        "title": "Draft Proposal",
        "priority": "low"
    }, headers=headers)
    card_id = create_res.json()["id"]

    # 2. Edit main properties
    update_payload = {
        "title": "Finalized Proposal",
        "description": "Reviewed and updated proposal details",
        "priority": "medium"
    }
    update_res = await async_client.put(f"/api/v1/cards/{card_id}", json=update_payload, headers=headers)
    assert update_res.status_code == 200
    data = update_res.json()
    assert data["title"] == "Finalized Proposal"
    assert data["description"] == "Reviewed and updated proposal details"
    assert data["priority"] == "medium"

@pytest.mark.asyncio
async def test_remove_card(async_client: AsyncClient):
    headers, board_id, column_id = await setup_board_and_column(async_client, "remove_card@trilho.com")

    # 1. Create card
    create_res = await async_client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": column_id,
        "title": "Card to be removed",
        "priority": "low"
    }, headers=headers)
    card_id = create_res.json()["id"]

    # 2. Delete card
    delete_res = await async_client.delete(f"/api/v1/cards/{card_id}", headers=headers)
    assert delete_res.status_code == 204

@pytest.mark.asyncio
async def test_card_internal_props_checklist(async_client: AsyncClient):
    headers, board_id, column_id = await setup_board_and_column(async_client, "checklist_card@trilho.com")

    # 1. Create card
    create_res = await async_client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": column_id,
        "title": "Sub-tasks Test Card"
    }, headers=headers)
    card_id = create_res.json()["id"]

    # 2. ADD internal prop (checklist sub-task)
    add_item_res = await async_client.post(f"/api/v1/cards/{card_id}/checklist", json={
        "text": "Write unit tests"
    }, headers=headers)
    assert add_item_res.status_code == 200
    card_data = add_item_res.json()
    assert len(card_data["checklist"]) == 1
    item = card_data["checklist"][0]
    assert item["text"] == "Write unit tests"
    assert item["completed"] is False
    item_id = item["id"]

    # 3. EDIT internal prop (toggle checklist item completed)
    toggle_res = await async_client.patch(f"/api/v1/cards/{card_id}/checklist/{item_id}", json={
        "completed": True,
        "text": "Write unit tests [DONE]"
    }, headers=headers)
    assert toggle_res.status_code == 200
    updated_card = toggle_res.json()
    updated_item = updated_card["checklist"][0]
    assert updated_item["completed"] is True
    assert updated_item["text"] == "Write unit tests [DONE]"

    # 4. REMOVE internal prop (delete checklist item)
    delete_item_res = await async_client.delete(f"/api/v1/cards/{card_id}/checklist/{item_id}", headers=headers)
    assert delete_item_res.status_code == 200
    final_card = delete_item_res.json()
    assert len(final_card["checklist"]) == 0

@pytest.mark.asyncio
async def test_card_assignee_restriction(async_client: AsyncClient):
    import uuid
    unique_email = f"non_member_{uuid.uuid4().hex[:6]}@trilho.com"
    owner_email = f"owner_{uuid.uuid4().hex[:6]}@trilho.com"
    headers, board_id, column_id = await setup_board_and_column(async_client, owner_email)

    # Register non-member user
    reg_res = await async_client.post("/api/v1/auth/register", json={
        "name": "Non Member",
        "email": unique_email,
        "password": "password123"
    })
    assert reg_res.status_code == 201
    non_member_id = reg_res.json()["id"]

    # 1. Attempt to create card with non-member assignee -> 400 Bad Request
    fail_res = await async_client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": column_id,
        "title": "Restricted Card",
        "assignee_id": non_member_id
    }, headers=headers)
    assert fail_res.status_code == 400
    assert "Assignee must be an accepted board member" in fail_res.json()["detail"]

    # 2. Invite non-member and accept
    await async_client.post(f"/api/v1/boards/{board_id}/invitations", json={
        "email": unique_email
    }, headers=headers)

    login_non_member = await async_client.post("/api/v1/auth/login", data={
        "username": unique_email,
        "password": "password123"
    })
    non_member_headers = {"Authorization": f"Bearer {login_non_member.json()['access_token']}"}
    await async_client.post(f"/api/v1/boards/{board_id}/invitations/accept", headers=non_member_headers)

    # 3. Create card with accepted member assignee -> 201 Created
    success_res = await async_client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": column_id,
        "title": "Allowed Card",
        "assignee_id": non_member_id
    }, headers=headers)
    assert success_res.status_code == 201
    assert success_res.json()["assignee"]["id"] == non_member_id
