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
    create_res = await async_client.post("/api/v1/boards/", json={
        "title": "Old Board Title",
        "description": "Old description"
    }, headers=headers)
    board_id = create_res.json()["id"]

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
    create_res = await async_client.post("/api/v1/boards/", json={
        "title": "Board To Delete",
        "description": "Will be deleted"
    }, headers=headers)
    board_id = create_res.json()["id"]

    delete_res = await async_client.delete(f"/api/v1/boards/{board_id}", headers=headers)
    assert delete_res.status_code == 204

    get_res = await async_client.get(f"/api/v1/boards/{board_id}", headers=headers)
    assert get_res.status_code == 404

@pytest.mark.asyncio
async def test_board_invitation_flow(async_client: AsyncClient):
    owner_headers = await get_auth_headers(async_client, "inv_owner@trilho.com")
    invitee_headers = await get_auth_headers(async_client, "inv_user@trilho.com")

    # 1. Owner creates board
    board_res = await async_client.post("/api/v1/boards/", json={
        "title": "Collaborative Board",
        "description": "Invitation test"
    }, headers=owner_headers)
    board_id = board_res.json()["id"]

    # 2. Owner invites user by email
    invite_res = await async_client.post(f"/api/v1/boards/{board_id}/invitations", json={
        "email": "inv_user@trilho.com"
    }, headers=owner_headers)
    assert invite_res.status_code == 200
    board_data = invite_res.json()
    assert len(board_data["invitations"]) == 1
    assert board_data["invitations"][0]["email"] == "inv_user@trilho.com"
    assert board_data["invitations"][0]["status"] == "pending"

    # 3. Invitee checks pending invitations
    pending_res = await async_client.get("/api/v1/boards/invitations/pending", headers=invitee_headers)
    assert pending_res.status_code == 200
    pending_boards = pending_res.json()
    assert len(pending_boards) == 1
    assert pending_boards[0]["id"] == board_id

    # 4. Invitee accepts invitation
    accept_res = await async_client.post(f"/api/v1/boards/{board_id}/invitations/accept", headers=invitee_headers)
    assert accept_res.status_code == 200

    # 5. Invitee lists active boards and sees the board
    my_boards_res = await async_client.get("/api/v1/boards/", headers=invitee_headers)
    assert my_boards_res.status_code == 200
    active_boards = my_boards_res.json()
    assert any(b["id"] == board_id for b in active_boards)

    # 6. Owner removes member
    # Find invitee user ID from members list
    member_id = [m["id"] for m in accept_res.json()["members"] if m["email"] == "inv_user@trilho.com"][0]
    remove_res = await async_client.delete(f"/api/v1/boards/{board_id}/members/{member_id}", headers=owner_headers)
    assert remove_res.status_code == 200
    assert not any(m["email"] == "inv_user@trilho.com" for m in remove_res.json()["members"])

@pytest.mark.asyncio
async def test_only_owner_can_edit_or_delete_board(async_client: AsyncClient):
    owner_headers = await get_auth_headers(async_client, "owner_sec@trilho.com")
    member_headers = await get_auth_headers(async_client, "member_sec@trilho.com")

    # 1. Owner creates board & invites member
    board_res = await async_client.post("/api/v1/boards/", json={
        "title": "Owner Secured Board",
        "description": "Owner only edits"
    }, headers=owner_headers)
    board_id = board_res.json()["id"]

    await async_client.post(f"/api/v1/boards/{board_id}/invitations", json={
        "email": "member_sec@trilho.com"
    }, headers=owner_headers)
    await async_client.post(f"/api/v1/boards/{board_id}/invitations/accept", headers=member_headers)

    # 2. Member attempts to edit board -> 403 Forbidden
    edit_fail = await async_client.put(f"/api/v1/boards/{board_id}", json={
        "title": "Hacked Title"
    }, headers=member_headers)
    assert edit_fail.status_code == 403

    # 3. Member attempts to delete board -> 403 Forbidden
    delete_fail = await async_client.delete(f"/api/v1/boards/{board_id}", headers=member_headers)
    assert delete_fail.status_code == 403

    # 4. Owner edits board -> 200 OK
    edit_success = await async_client.put(f"/api/v1/boards/{board_id}", json={
        "title": "Legit Title Update"
    }, headers=owner_headers)
    assert edit_success.status_code == 200
    assert edit_success.json()["title"] == "Legit Title Update"
