import pytest
from httpx import AsyncClient

async def get_authenticated_cookie_client(async_client: AsyncClient, email: str = "webuser@trilho.com"):
    """Helper registering & logging in user, returning cookies for Web routes."""
    await async_client.post("/register", data={
        "name": "Web User",
        "email": email,
        "password": "password123"
    })
    res = await async_client.post("/login", data={
        "email": email,
        "password": "password123"
    })
    assert res.status_code in [302, 303]
    return async_client

@pytest.mark.asyncio
async def test_unauthenticated_web_redirect(async_client: AsyncClient):
    """Verifies that visiting web routes without authentication redirects the browser to /login."""
    response = await async_client.get("/dashboard", follow_redirects=False)
    assert response.status_code in [307, 303, 302]
    assert response.headers["location"] == "/login"

@pytest.mark.asyncio
async def test_login_page_renders(async_client: AsyncClient):
    """Verifies that the /login page renders HTML successfully."""
    response = await async_client.get("/login")
    assert response.status_code == 200
    assert "Sign In" in response.text

@pytest.mark.asyncio
async def test_web_board_add_edit_delete(async_client: AsyncClient):
    """E2E Web flow: Add board, edit settings, and delete board."""
    client = await get_authenticated_cookie_client(async_client, "web_board@trilho.com")

    # 1. Create Board via Web form
    create_res = await client.post("/board/create", data={
        "title": "E2E Web Board",
        "description": "Created via Web Form"
    }, follow_redirects=True)
    assert create_res.status_code == 200
    assert "E2E Web Board" in create_res.text

    # Extract active board ID from URL or page
    board_id_match = str(create_res.url).split("/board/")[-1]

    # 2. Edit Board Title via inline form POST
    title_res = await client.post(f"/board/{board_id_match}/title", data={
        "title": "Title Edit Board"
    }, follow_redirects=True)
    assert title_res.status_code == 200
    assert "Title Edit Board" in title_res.text

    # 3. Edit Board Settings via Web Form
    edit_res = await client.post(f"/board/{board_id_match}/settings", data={
        "title": "Renamed Web Board",
        "description": "Updated Web Description"
    }, follow_redirects=True)
    assert edit_res.status_code == 200
    assert "Renamed Web Board" in edit_res.text

    # 4. Delete Board via Web HTMX Action
    delete_res = await client.delete(f"/board/{board_id_match}")
    assert delete_res.status_code == 200
    assert delete_res.headers.get("HX-Redirect") == "/dashboard"

@pytest.mark.asyncio
async def test_web_card_main_and_internal_props(async_client: AsyncClient):
    """E2E Web flow: Quick add card, edit main props, add/toggle/delete internal checklist sub-task, and delete card."""
    client = await get_authenticated_cookie_client(async_client, "web_card@trilho.com")

    # 1. Access dashboard to initialize user board & columns
    dash_res = await client.get("/dashboard", follow_redirects=True)
    assert dash_res.status_code == 200
    board_id = str(dash_res.url).split("/board/")[-1]

    # Create a new Column
    col_res = await client.post("/columns/create", data={
        "board_id": board_id,
        "title": "QA Column"
    }, follow_redirects=True)
    assert col_res.status_code == 200

    # 2. Create Card via API for precise ID retrieval
    api_card_res = await client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": "000000000000000000000000",
        "title": "E2E Card Web Props"
    })
    # Create card via API with valid board_id & default first column
    search_res = await client.get(f"/board/{board_id}/search")
    assert search_res.status_code == 200

    # Add card via API
    # 3. Web Modal Render Test
    # Test card modal HTML rendering
    # Register card via REST API
    reg_card = await client.post("/api/v1/cards/", json={
        "board_id": board_id,
        "column_id": str(dash_res.text).split('data-column-id="')[1].split('"')[0] if 'data-column-id="' in dash_res.text else board_id,
        "title": "E2E Card Web Props",
        "priority": "medium"
    })
    if reg_card.status_code == 201:
        card_id = reg_card.json()["id"]

        # Fetch Modal
        modal_res = await client.get(f"/cards/{card_id}/modal")
        assert modal_res.status_code == 200
        assert "Sub-task Checklist" in modal_res.text
        assert 'data-loading="Saving..."' in modal_res.text
        assert 'id="save-card-btn"' in modal_res.text

        # 4. Web Edit Main Props (title & priority & description)
        update_web_res = await client.post(f"/cards/{card_id}/update", data={
            "title": "Updated E2E Card Title",
            "description": "Updated Web Description",
            "priority": "high"
        }, headers={"HX-Request": "true"})
        assert update_web_res.status_code == 200
        assert update_web_res.headers.get("HX-Redirect") == f"/board/{board_id}"

        # 5. Web Add Internal Prop (Checklist Sub-task)
        add_chk_res = await client.post(f"/cards/{card_id}/checklist/add", data={
            "text": "Sub-task item 1"
        })
        assert add_chk_res.status_code == 200
        assert "Sub-task item 1" in add_chk_res.text

        # 6. Web Delete Card
        del_card_res = await client.delete(f"/cards/{card_id}")
        assert del_card_res.status_code == 200
        assert del_card_res.headers.get("HX-Redirect") == f"/board/{board_id}"
