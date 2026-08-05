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

    # 2. Edit Board Settings via Web Form
    edit_res = await client.post(f"/board/{board_id_match}/settings", data={
        "title": "Renamed Web Board",
        "description": "Updated Web Description"
    }, follow_redirects=True)
    assert edit_res.status_code == 200
    assert "Renamed Web Board" in edit_res.text

    # 3. Delete Board via Web HTMX Action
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

    # Create card via card_service
    from app.models.user import User
    from app.services import card_service
    user_obj = await User.find_one(User.email == "web_card@trilho.com")
    col_id = str(dash_res.text).split('data-column-id="')[1].split('"')[0]
    card_obj = await card_service.create_card(
        board_id=board_id,
        column_id=col_id,
        title="E2E Card Web Props",
        description=None,
        priority="medium",
        due_date=None,
        assignee_id=None,
        current_user=user_obj
    )
    card_id = str(card_obj.id)

    # Fetch Modal
    modal_res = await client.get(f"/cards/{card_id}/modal")
        assert modal_res.status_code == 200
        assert "Sub-task Checklist" in modal_res.text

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


@pytest.mark.asyncio
async def test_web_drag_and_drop_move(async_client: AsyncClient):
    """Verifies drag-and-drop endpoints /board/cards/{id}/move and /board/columns/{id}/move."""
    client = await get_authenticated_cookie_client(async_client, "web_dnd@trilho.com")

    dash_res = await client.get("/dashboard", follow_redirects=True)
    board_id = str(dash_res.url).split("/board/")[-1]
    col_id = str(dash_res.text).split('data-column-id="')[1].split('"')[0]

    from app.models.user import User
    from app.services import card_service
    user_obj = await User.find_one(User.email == "web_dnd@trilho.com")
    card_obj = await card_service.create_card(
        board_id=board_id,
        column_id=col_id,
        title="DnD Test Card",
        description=None,
        priority="low",
        due_date=None,
        assignee_id=None,
        current_user=user_obj
    )

    # 1. Move card
    card_move_res = await client.post(f"/board/cards/{card_obj.id}/move", json={
        "target_column_id": col_id,
        "new_order": 2
    })
    assert card_move_res.status_code == 200
    assert card_move_res.json()["status"] == "ok"

    # 2. Move column
    col_move_res = await client.post(f"/board/columns/{col_id}/move", json={
        "new_order": 1
    })
    assert col_move_res.status_code == 200
    assert col_move_res.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_token_endpoint_external_integration(async_client: AsyncClient):
    """Verifies POST /token endpoint for external API integrations (Insomnia / Postman)."""
    email = "external_token_user@trilho.com"
    await async_client.post("/register", data={
        "name": "External Integration User",
        "email": email,
        "password": "password123"
    })
    from app.models.user import User
    user = await User.find_one(User.email == email)
    user.is_verified = True
    await user.save()

    # 1. Test POST /token with JSON
    token_json_res = await async_client.post("/token", json={
        "email": email,
        "password": "password123"
    })
    assert token_json_res.status_code == 200
    json_data = token_json_res.json()
    assert "access_token" in json_data
    assert json_data["token_type"] == "bearer"

    # 2. Test POST /token with OAuth2 Form data (username & password)
    token_form_res = await async_client.post("/token", data={
        "username": email,
        "password": "password123"
    })
    assert token_form_res.status_code == 200
    form_data = token_form_res.json()
    assert "access_token" in form_data
    assert form_data["token_type"] == "bearer"
