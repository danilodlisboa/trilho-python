import uuid
from datetime import datetime
from typing import Optional
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.web.deps import get_current_user
from app.models.board import Board
from app.models.card import Card, ChecklistItem, PriorityEnum
from app.models.column import Column
from app.models.custom_field import CustomFieldDefinition, CustomFieldType, CustomFieldValue
from app.models.user import User
from app.services import board_service, card_service, custom_field_service

router = APIRouter(tags=["Web Board"])
templates = Jinja2Templates(directory="app/templates")

def get_link_id(link_obj) -> str:
    """Safely extracts string ID whether link_obj is a fetched document, a Beanie Link, or an ObjectId."""
    if hasattr(link_obj, "id"):
        return str(link_obj.id)
    if hasattr(link_obj, "ref"):
        return str(link_obj.ref.id)
    return str(link_obj)

async def get_user_boards(user: User) -> tuple[list[Board], list[Board]]:
    boards = await Board.find_all().to_list()
    user_boards = []
    pending_boards = []
    user_email = user.email.lower()
    for b in boards:
        await b.fetch_all_links()
        is_owner = b.owner_id and str(b.owner_id.id) == str(user.id)
        is_member = any(str(m.id) == str(user.id) for m in b.member_ids if m)
        if is_owner or is_member:
            user_boards.append(b)
        else:
            has_pending = any(
                inv.email.lower() == user_email and inv.status == "pending"
                for inv in b.invitations
            )
            if has_pending:
                pending_boards.append(b)
    return user_boards, pending_boards

@router.get("/boards")
async def list_user_boards(current_user: User = Depends(get_current_user)):
    """Returns list of boards owned by or shared with the authenticated user (JSON format)."""
    user_boards, pending_boards = await get_user_boards(current_user)
    return {
        "boards": [
            {
                "id": str(b.id),
                "title": b.title,
                "description": b.description,
                "owner_id": str(b.owner_id.id) if b.owner_id else "",
                "created_at": b.created_at,
                "is_owner": str(b.owner_id.id) == str(current_user.id) if b.owner_id else False
            }
            for b in user_boards
        ],
        "pending_invitations": [
            {
                "id": str(b.id),
                "title": b.title,
                "description": b.description,
                "owner": b.owner_id.name if b.owner_id else ""
            }
            for b in pending_boards
        ]
    }


@router.api_route("/", methods=["GET", "POST"], response_class=HTMLResponse)
async def root_redirect():
    return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)

@router.api_route("/dashboard", methods=["GET", "POST"], response_class=HTMLResponse)
async def dashboard(request: Request, current_user: User = Depends(get_current_user)):
    user_boards, pending_boards = await get_user_boards(current_user)
    if user_boards:
        return RedirectResponse(url=f"/board/{user_boards[0].id}", status_code=status.HTTP_303_SEE_OTHER)
    if pending_boards:
        return RedirectResponse(url=f"/board/{pending_boards[0].id}", status_code=status.HTTP_303_SEE_OTHER)
    
    # If no boards, create a default board for user
    board = Board(
        title="🚀 My First Kanban Board",
        description="Welcome to Trilho! Drag cards, edit details, and add team members.",
        owner_id=current_user,
        member_ids=[current_user]
    )
    await board.insert()
    col_names = ["To Do", "In Progress", "In Review", "Done"]
    for idx, name in enumerate(col_names):
        col = Column(board_id=board, title=name, order=idx)
        await col.insert()
    
    return RedirectResponse(url=f"/board/{board.id}", status_code=status.HTTP_303_SEE_OTHER)

@router.api_route("/board/{board_id}", methods=["GET", "POST"], response_class=HTMLResponse)
async def get_board_view(
    request: Request,
    board_id: str,
    q: Optional[str] = None,
    priority: Optional[str] = None,
    assignee_id: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    
    await board.fetch_all_links()
    is_owner = board.owner_id and str(board.owner_id.id) == str(current_user.id)
    is_member = any(str(m.id) == str(current_user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)

    user_boards, pending_boards = await get_user_boards(current_user)
    
    # Retrieve columns & cards for this board
    columns = await Column.find(Column.board_id.id == board.id).sort(Column.order).to_list()
    
    cards = await Card.find(Card.board_id.id == board.id).sort(Card.order).to_list()
    for card in cards:
        await card.fetch_all_links()

    # Apply Filters if provided
    filtered_cards = cards
    if q:
        filtered_cards = [c for c in filtered_cards if q.lower() in c.title.lower() or (c.description and q.lower() in c.description.lower())]
    if priority and priority != "all":
        filtered_cards = [c for c in filtered_cards if c.priority.value == priority]
    if assignee_id and assignee_id != "all":
        filtered_cards = [c for c in filtered_cards if c.assignee_id and str(c.assignee_id.id) == assignee_id]

    # Map cards by column_id
    columns_data = []
    for col in columns:
        col_cards = [c for c in filtered_cards if c.column_id and str(c.column_id.id) == str(col.id)]
        columns_data.append({
            "column": col,
            "cards": col_cards,
            "count": len(col_cards)
        })

    # Available accepted team members for assignment
    allowed_assignees = []
    if board.owner_id:
        allowed_assignees.append(board.owner_id)
    for m in board.member_ids:
        if m and not any(str(u.id) == str(m.id) for u in allowed_assignees):
            allowed_assignees.append(m)

    board_cfs = await CustomFieldDefinition.find(CustomFieldDefinition.board_id.id == board.id).to_list()
    default_fields = [f for f in board_cfs if f.is_default]

    is_json_client = (
        "application/json" in request.headers.get("accept", "") or
        "application/json" in request.headers.get("content-type", "")
    )
    if is_json_client:
        return {
            "board": {
                "id": str(board.id),
                "title": board.title,
                "description": board.description,
                "owner_id": str(board.owner_id.id) if board.owner_id else "",
                "created_at": board.created_at
            },
            "columns": [
                {
                    "id": str(cd["column"].id),
                    "title": cd["column"].title,
                    "order": cd["column"].order,
                    "cards": [
                        {
                            "id": str(c.id),
                            "title": c.title,
                            "description": c.description,
                            "priority": c.priority.value,
                            "due_date": c.due_date,
                            "order": c.order,
                            "assignee_id": str(c.assignee_id.id) if c.assignee_id else None
                        }
                        for c in cd["cards"]
                    ]
                }
                for cd in columns_data
            ]
        }

    return templates.TemplateResponse(
        request=request,
        name="board/index.html",
        context={
            "current_user": current_user,
            "active_board": board,
            "user_boards": user_boards,
            "pending_boards": pending_boards,
            "columns_data": columns_data,
            "all_users": allowed_assignees,
            "default_fields": default_fields,
            "board_custom_fields": board_cfs,
            "search_query": q or "",
            "selected_priority": priority or "all",
            "selected_assignee": assignee_id or "all",
            "str": str
        }
    )

# HTMX Search & Filter Swap Endpoint
@router.get("/board/{board_id}/search", response_class=HTMLResponse)
async def board_search_htmx(
    request: Request,
    board_id: str,
    q: Optional[str] = None,
    priority: Optional[str] = None,
    assignee_id: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    
    columns = await Column.find(Column.board_id.id == board.id).sort(Column.order).to_list()
    cards = await Card.find(Card.board_id.id == board.id).sort(Card.order).to_list()
    for card in cards:
        await card.fetch_all_links()

    filtered_cards = cards
    if q:
        filtered_cards = [c for c in filtered_cards if q.lower() in c.title.lower() or (c.description and q.lower() in c.description.lower())]
    if priority and priority != "all":
        filtered_cards = [c for c in filtered_cards if c.priority.value == priority]
    if assignee_id and assignee_id != "all":
        filtered_cards = [c for c in filtered_cards if c.assignee_id and str(c.assignee_id.id) == assignee_id]

    columns_data = []
    for col in columns:
        col_cards = [c for c in filtered_cards if c.column_id and str(c.column_id.id) == str(col.id)]
        columns_data.append({
            "column": col,
            "cards": col_cards,
            "count": len(col_cards)
        })

    return templates.TemplateResponse(
        request=request,
        name="partials/columns_container.html",
        context={
            "columns_data": columns_data,
            "active_board": board,
            "current_user": current_user,
            "str": str
        }
    )

# Create Board Action
@router.post("/board/create")
async def create_board_web(
    title: str = Form(...),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user)
):
    board = Board(
        title=title,
        description=description,
        owner_id=current_user,
        member_ids=[current_user]
    )
    await board.insert()

    col_names = ["To Do", "In Progress", "In Review", "Done"]
    for idx, name in enumerate(col_names):
        col = Column(board_id=board, title=name, order=idx)
        await col.insert()

    return RedirectResponse(url=f"/board/{board.id}", status_code=status.HTTP_303_SEE_OTHER)

# Edit Board Title (Board Owner Only)
@router.post("/board/{board_id}/title")
async def update_board_title_web(
    board_id: str,
    title: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    
    await board.fetch_all_links()
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Only board owner can edit this board")

    board.title = title
    await board.save()
    return HTMLResponse(content=f'<h1 class="text-xl font-bold text-slate-100 cursor-pointer" hx-get="/board/{board_id}" hx-target="body">{board.title}</h1>')

# Update Board Settings (Board Owner Only)
@router.post("/board/{board_id}/settings")
async def update_board_settings_web(
    board_id: str,
    title: str = Form(...),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    
    await board.fetch_all_links()
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Only board owner can edit this board")

    board.title = title
    board.description = description
    await board.save()
    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)

# Invite Member Web Action
@router.post("/board/{board_id}/invite")
async def invite_member_web(
    request: Request,
    board_id: str,
    email: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")

    await board.fetch_all_links()
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Only board owner can send invitations")

    normalized_email = email.strip().lower()
    
    is_owner = board.owner_id and board.owner_id.email.lower() == normalized_email
    is_member = any(m and m.email.lower() == normalized_email for m in board.member_ids)
    is_pending = any(inv.email.lower() == normalized_email and inv.status == "pending" for inv in board.invitations)

    if not is_owner and not is_member and not is_pending:
        from app.models.board import BoardInvitation
        board.invitations.append(BoardInvitation(email=normalized_email, status="pending", invited_by=str(current_user.id)))
        await board.save()

    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)

# Accept Invitation Web Action
@router.post("/board/{board_id}/invitations/accept")
async def accept_invitation_web(
    board_id: str,
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")

    await board.fetch_all_links()
    user_email = current_user.email.lower()
    for inv in board.invitations:
        if inv.email.lower() == user_email and inv.status == "pending":
            inv.status = "accepted"
            break
            
    if not any(str(m.id) == str(current_user.id) for m in board.member_ids if m):
        board.member_ids.append(current_user)

    await board.save()
    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)

# Decline Invitation Web Action
@router.post("/board/{board_id}/invitations/decline")
async def decline_invitation_web(
    board_id: str,
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")

    user_email = current_user.email.lower()
    board.invitations = [
        inv for inv in board.invitations
        if not (inv.email.lower() == user_email and inv.status == "pending")
    ]
    await board.save()
    return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)

# Remove Member / Cancel Invitation Web Action
@router.delete("/board/{board_id}/members/{identifier}")
async def remove_member_web(
    board_id: str,
    identifier: str,
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")

    await board.fetch_all_links()
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Only board owner can remove members")

    if identifier != str(board.owner_id.id):
        board.member_ids = [m for m in board.member_ids if m and str(m.id) != identifier and m.email.lower() != identifier.lower()]
        board.invitations = [inv for inv in board.invitations if inv.id != identifier and inv.email.lower() != identifier.lower()]
        await board.save()

    return Response(headers={"HX-Redirect": f"/board/{board_id}"})

# Delete Board Web (Board Owner Only)
@router.delete("/board/{board_id}")
async def delete_board_web(board_id: str, current_user: User = Depends(get_current_user)):
    await board_service.delete_board(board_id, current_user)
    return Response(headers={"HX-Redirect": "/dashboard"})

# Column Actions
@router.post("/columns/create")
async def create_column_web(
    request: Request,
    board_id: str = Form(...),
    title: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    
    existing = await Column.find(Column.board_id.id == board.id).to_list()
    col = Column(board_id=board, title=title, order=len(existing))
    await col.insert()

    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)

@router.delete("/columns/{column_id}")
async def delete_column_web(column_id: str, current_user: User = Depends(get_current_user)):
    try:
        col = await Column.get(PydanticObjectId(column_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Column not found")
    
    board_id = get_link_id(col.board_id)
    cards = await Card.find(Card.column_id.id == col.id).to_list()
    for card in cards:
        await card.delete()
    await col.delete()
    
    return Response(headers={"HX-Redirect": f"/board/{board_id}"})

@router.post("/columns/{column_id}/title")
async def update_column_title_web(
    column_id: str,
    title: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    try:
        col = await Column.get(PydanticObjectId(column_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Column not found")
    
    col.title = title
    await col.save()
    board_id = get_link_id(col.board_id)
    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)


# Drag-and-Drop Reordering Actions
@router.post("/board/cards/{card_id}/move")
@router.patch("/board/cards/{card_id}/move")
async def move_card_web(
    card_id: str,
    request: Request,
    target_column_id: Optional[str] = Form(None),
    new_order: Optional[int] = Form(None),
    current_user: User = Depends(get_current_user)
):
    if target_column_id is None or new_order is None:
        try:
            body = await request.json()
            target_column_id = body.get("target_column_id")
            new_order = body.get("new_order", 0)
        except Exception:
            pass

    if not target_column_id:
        raise HTTPException(status_code=400, detail="target_column_id is required")

    card = await card_service.move_card(
        card_id=card_id,
        target_column_id=target_column_id,
        position=new_order if new_order is not None else 0,
        current_user=current_user
    )
    return {"status": "ok", "card_id": str(card.id), "column_id": str(card.column_id.id), "order": card.order}


@router.post("/board/columns/{column_id}/move")
@router.patch("/board/columns/{column_id}/move")
async def move_column_web(
    column_id: str,
    request: Request,
    new_order: Optional[int] = Form(None),
    current_user: User = Depends(get_current_user)
):
    if new_order is None:
        try:
            body = await request.json()
            new_order = body.get("new_order", 0)
        except Exception:
            pass

    try:
        col = await Column.get(PydanticObjectId(column_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Column not found")

    if not col:
        raise HTTPException(status_code=404, detail="Column not found")

    col.order = max(0, new_order if new_order is not None else 0)
    await col.save()
    return {"status": "ok", "column_id": str(col.id), "order": col.order}


# Card Quick Create Action
@router.post("/cards/create-quick")
async def create_card_quick_web(
    request: Request,
    board_id: str = Form(...),
    column_id: str = Form(...),
    title: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
        col = await Column.get(PydanticObjectId(column_id))
    except Exception:
        board = col = None

    if not board or not col:
        raise HTTPException(status_code=404, detail="Board or Column not found")
    
    existing = await Card.find(Card.column_id.id == col.id).to_list()

    board_cfs = await CustomFieldDefinition.find(CustomFieldDefinition.board_id.id == board.id).to_list()
    default_cfs = [f for f in board_cfs if f.is_default]
    initial_custom_fields = [
        CustomFieldValue(
            field_id=str(df.id),
            name=df.name,
            field_type=df.field_type,
            value=df.default_value,
            options=df.options
        )
        for df in default_cfs
    ]

    card = Card(
        board_id=board,
        column_id=col,
        title=title,
        priority=PriorityEnum.MEDIUM,
        custom_fields=initial_custom_fields,
        order=len(existing)
    )
    await card.insert()
    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)

# Card Detail Modal HTML Fetch
@router.get("/cards/{card_id}/modal", response_class=HTMLResponse)
async def card_modal_web(request: Request, card_id: str, current_user: User = Depends(get_current_user)):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    
    await card.fetch_all_links()
    board = card.board_id
    await board.fetch_all_links()
    
    # Strictly filter confirmed board members ONLY: owner + accepted member_ids
    confirmed_members = []
    if board.owner_id:
        confirmed_members.append(board.owner_id)
    for m in board.member_ids:
        if m and not any(str(u.id) == str(m.id) for u in confirmed_members):
            confirmed_members.append(m)

    completed_count = sum(1 for item in card.checklist if item.completed)
    total_count = len(card.checklist)
    progress_percentage = int((completed_count / total_count * 100)) if total_count > 0 else 0

    return templates.TemplateResponse(
        request=request,
        name="partials/card_modal.html",
        context={
            "card": card,
            "board": board,
            "all_users": confirmed_members,
            "completed_count": completed_count,
            "total_count": total_count,
            "progress_percentage": progress_percentage,
            "current_user": current_user,
            "str": str
        }
    )

# Card Update Attributes (HTMX)
@router.post("/cards/{card_id}/update", response_class=HTMLResponse)
async def update_card_web(
    request: Request,
    card_id: str,
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    priority: Optional[str] = Form(None),
    due_date: Optional[str] = Form(None),
    assignee_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user)
):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    
    if title is not None:
        card.title = title
    if description is not None:
        card.description = description
    if priority is not None:
        card.priority = PriorityEnum(priority)
    if due_date is not None:
        if due_date.strip():
            card.due_date = datetime.fromisoformat(due_date)
        else:
            card.due_date = None
    if assignee_id is not None:
        if assignee_id == "" or assignee_id == "none":
            card.assignee_id = None
        else:
            try:
                candidate = await User.get(PydanticObjectId(assignee_id))
            except Exception:
                candidate = None
            if candidate:
                await card.fetch_all_links()
                board = card.board_id
                if board:
                    await board.fetch_all_links()
                    is_owner = board.owner_id and str(board.owner_id.id) == str(candidate.id)
                    is_member = any(str(m.id) == str(candidate.id) for m in board.member_ids if m)
                    if is_owner or is_member:
                        card.assignee_id = candidate
                    else:
                        raise HTTPException(status_code=400, detail="Assignee must be an accepted board member")
            else:
                card.assignee_id = None

    # Parse and save custom fields values submitted in card form
    form_data = await request.form()
    for cf in card.custom_fields:
        form_key = f"custom_field_{cf.field_id}"
        if form_key in form_data:
            val = str(form_data[form_key]).strip()
            cf.value = val if val else None

    await card.save()
    board_id = get_link_id(card.board_id)

    if request.headers.get("HX-Request"):
        return Response(headers={"HX-Redirect": f"/board/{board_id}"})
    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)


# Custom Fields Web Routes
@router.get("/cards/{card_id}/custom-fields/modal", response_class=HTMLResponse)
async def get_custom_fields_modal_web(
    request: Request,
    card_id: str,
    current_user: User = Depends(get_current_user)
):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")

    await card.fetch_all_links()
    board = card.board_id
    await board.fetch_all_links()

    is_owner = board.owner_id and str(board.owner_id.id) == str(current_user.id)
    is_member = any(str(m.id) == str(current_user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        raise HTTPException(status_code=403, detail="Access denied. You are not a member of this board")

    all_fields = await CustomFieldDefinition.find_all().to_list()
    board_fields = [f for f in all_fields if f.board_id and get_link_id(f.board_id) == str(board.id)]

    attached_field_ids = [cf.field_id for cf in card.custom_fields]

    return templates.TemplateResponse(
        request=request,
        name="partials/custom_field_modal.html",
        context={
            "card_id": card_id,
            "user_fields": board_fields,
            "attached_field_ids": attached_field_ids,
            "str": str
        }
    )


@router.post("/cards/{card_id}/custom-fields/create", response_class=HTMLResponse)
async def create_and_attach_custom_field_web(
    request: Request,
    card_id: str,
    current_user: User = Depends(get_current_user)
):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")

    await card.fetch_all_links()
    board = card.board_id
    await board.fetch_all_links()

    is_owner = board.owner_id and str(board.owner_id.id) == str(current_user.id)
    is_member = any(str(m.id) == str(current_user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        raise HTTPException(status_code=403, detail="Access denied. You are not a member of this board")

    form_data = await request.form()
    name = str(form_data.get("name", "")).strip()
    field_type = str(form_data.get("field_type", "text")).strip()
    raw_options = form_data.getlist("options")
    options = [str(opt).strip() for opt in raw_options if str(opt).strip()] if field_type == "select" else []

    if not name:
        raise HTTPException(status_code=400, detail="Field name is required")

    field_def = CustomFieldDefinition(
        board_id=board,
        name=name,
        field_type=CustomFieldType(field_type),
        options=options
    )
    await field_def.create()

    # Attach to card if not already attached
    if not any(cf.field_id == str(field_def.id) for cf in card.custom_fields):
        new_val = CustomFieldValue(
            field_id=str(field_def.id),
            name=field_def.name,
            field_type=field_def.field_type,
            value=None,
            options=field_def.options
        )
        card.custom_fields.append(new_val)
        await card.save()

    return await card_modal_web(request, card_id, current_user)


@router.post("/cards/{card_id}/custom-fields/attach/{field_id}", response_class=HTMLResponse)
async def attach_custom_field_web(
    request: Request,
    card_id: str,
    field_id: str,
    current_user: User = Depends(get_current_user)
):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")

    await card.fetch_all_links()
    board = card.board_id
    await board.fetch_all_links()

    is_owner = board.owner_id and str(board.owner_id.id) == str(current_user.id)
    is_member = any(str(m.id) == str(current_user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        raise HTTPException(status_code=403, detail="Access denied. You are not a member of this board")

    try:
        field_def = await CustomFieldDefinition.get(PydanticObjectId(field_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Custom field not found")

    if not field_def:
        raise HTTPException(status_code=404, detail="Custom field not found")

    await field_def.fetch_all_links()
    if get_link_id(field_def.board_id) != str(board.id):
        raise HTTPException(status_code=400, detail="Custom field definition does not belong to this board")

    if not any(cf.field_id == str(field_def.id) for cf in card.custom_fields):
        new_val = CustomFieldValue(
            field_id=str(field_def.id),
            name=field_def.name,
            field_type=field_def.field_type,
            value=None,
            options=field_def.options
        )
        card.custom_fields.append(new_val)
        await card.save()

    return await card_modal_web(request, card_id, current_user)


@router.post("/cards/{card_id}/custom-fields/detach/{field_id}", response_class=HTMLResponse)
async def detach_custom_field_web(
    request: Request,
    card_id: str,
    field_id: str,
    current_user: User = Depends(get_current_user)
):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")

    await card.fetch_all_links()
    board = card.board_id
    await board.fetch_all_links()

    is_owner = board.owner_id and str(board.owner_id.id) == str(current_user.id)
    is_member = any(str(m.id) == str(current_user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        raise HTTPException(status_code=403, detail="Access denied. You are not a member of this board")

    card.custom_fields = [cf for cf in card.custom_fields if cf.field_id != field_id]
    await card.save()

    return await card_modal_web(request, card_id, current_user)

@router.delete("/cards/{card_id}")
async def delete_card_web(card_id: str, current_user: User = Depends(get_current_user)):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    
    board_id = get_link_id(card.board_id)
    await card.delete()
    return Response(headers={"HX-Redirect": f"/board/{board_id}"})

# Checklist Item HTMX actions
@router.post("/cards/{card_id}/checklist/add", response_class=HTMLResponse)
async def add_checklist_web(request: Request, card_id: str, text: str = Form(...), current_user: User = Depends(get_current_user)):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    
    item = ChecklistItem(id=str(uuid.uuid4()), text=text, completed=False)
    card.checklist.append(item)
    await card.save()
    
    completed_count = sum(1 for i in card.checklist if i.completed)
    total_count = len(card.checklist)
    progress_percentage = int((completed_count / total_count * 100)) if total_count > 0 else 0

    return templates.TemplateResponse(
        request=request,
        name="partials/checklist_section.html",
        context={
            "card": card,
            "completed_count": completed_count,
            "total_count": total_count,
            "progress_percentage": progress_percentage
        }
    )

@router.post("/cards/{card_id}/checklist/{item_id}/toggle", response_class=HTMLResponse)
async def toggle_checklist_web(request: Request, card_id: str, item_id: str, current_user: User = Depends(get_current_user)):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    
    for item in card.checklist:
        if item.id == item_id:
            item.completed = not item.completed
            break
    await card.save()

    completed_count = sum(1 for i in card.checklist if i.completed)
    total_count = len(card.checklist)
    progress_percentage = int((completed_count / total_count * 100)) if total_count > 0 else 0

    return templates.TemplateResponse(
        request=request,
        name="partials/checklist_section.html",
        context={
            "card": card,
            "completed_count": completed_count,
            "total_count": total_count,
            "progress_percentage": progress_percentage
        }
    )

@router.delete("/cards/{card_id}/checklist/{item_id}", response_class=HTMLResponse)
async def delete_checklist_web(request: Request, card_id: str, item_id: str, current_user: User = Depends(get_current_user)):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    
    card.checklist = [i for i in card.checklist if i.id != item_id]
    await card.save()

    completed_count = sum(1 for i in card.checklist if i.completed)
    total_count = len(card.checklist)
    progress_percentage = int((completed_count / total_count * 100)) if total_count > 0 else 0

    return templates.TemplateResponse(
        request=request,
        name="partials/checklist_section.html",
        context={
            "card": card,
            "completed_count": completed_count,
            "total_count": total_count,
            "progress_percentage": progress_percentage
        }
    )


# Default Fields Management Web Routes
@router.get("/board/{board_id}/default-fields/modal", response_class=HTMLResponse)
async def get_default_fields_modal_web(
    request: Request,
    board_id: str,
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")

    await board.fetch_all_links()
    is_owner = board.owner_id and str(board.owner_id.id) == str(current_user.id)
    is_member = any(str(m.id) == str(current_user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        raise HTTPException(status_code=403, detail="Access denied")

    board_cfs = await CustomFieldDefinition.find(CustomFieldDefinition.board_id.id == board.id).to_list()

    return templates.TemplateResponse(
        request=request,
        name="partials/default_fields_modal.html",
        context={
            "board": board,
            "custom_fields": board_cfs,
            "current_user": current_user,
            "str": str
        }
    )


@router.post("/board/{board_id}/default-fields/create", response_class=HTMLResponse)
async def create_default_field_modal_web(
    request: Request,
    board_id: str,
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")

    await board.fetch_all_links()
    is_owner = board.owner_id and str(board.owner_id.id) == str(current_user.id)
    is_member = any(str(m.id) == str(current_user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        raise HTTPException(status_code=403, detail="Access denied")

    form_data = await request.form()
    name = str(form_data.get("new_field_name", "")).strip()
    field_type = str(form_data.get("new_field_type", "text")).strip()
    raw_options = form_data.getlist("new_field_options")
    options = [str(opt).strip() for opt in raw_options if str(opt).strip()] if field_type == "select" else []
    is_default = "new_field_is_default" in form_data
    def_val = form_data.get("new_field_default_value")
    default_value = str(def_val).strip() if def_val and str(def_val).strip() else None

    if name:
        field_def = CustomFieldDefinition(
            board_id=board,
            name=name,
            field_type=CustomFieldType(field_type),
            options=options,
            is_default=is_default,
            default_value=default_value
        )
        await field_def.create()

    return await get_default_fields_modal_web(request, board_id, current_user=current_user)


@router.post("/board/{board_id}/default-fields/save", response_class=HTMLResponse)
async def save_default_fields_web(
    request: Request,
    board_id: str,
    current_user: User = Depends(get_current_user)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")

    await board.fetch_all_links()
    is_owner = board.owner_id and str(board.owner_id.id) == str(current_user.id)
    is_member = any(str(m.id) == str(current_user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        raise HTTPException(status_code=403, detail="Access denied")

    form_data = await request.form()
    board_cfs = await CustomFieldDefinition.find(CustomFieldDefinition.board_id.id == board.id).to_list()

    for field in board_cfs:
        field_id_str = str(field.id)
        is_def = f"is_default_{field_id_str}" in form_data
        def_val = form_data.get(f"default_value_{field_id_str}")

        field.is_default = is_def
        field.default_value = str(def_val).strip() if def_val and str(def_val).strip() else None
        await field.save()

    # Check if a new field form was submitted alongside existing field defaults
    new_name = str(form_data.get("new_field_name", "")).strip()
    if new_name:
        new_field_type = str(form_data.get("new_field_type", "text")).strip()
        raw_options = form_data.getlist("new_field_options")
        new_options = [str(opt).strip() for opt in raw_options if str(opt).strip()] if new_field_type == "select" else []
        new_is_default = "new_field_is_default" in form_data
        new_def_val = form_data.get("new_field_default_value")
        new_default_value = str(new_def_val).strip() if new_def_val and str(new_def_val).strip() else None

        field_def = CustomFieldDefinition(
            board_id=board,
            name=new_name,
            field_type=CustomFieldType(new_field_type),
            options=new_options,
            is_default=new_is_default,
            default_value=new_default_value
        )
        await field_def.create()

    if request.headers.get("HX-Request") == "true":
        return Response(status_code=200, headers={"HX-Refresh": "true"})

    return await get_board_view(request, board_id, current_user=current_user)
