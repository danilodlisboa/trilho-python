import uuid
from datetime import datetime
from typing import Optional
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.api.v1.deps import get_current_user_web
from app.models.board import Board
from app.models.card import Card, ChecklistItem, PriorityEnum
from app.models.column import Column
from app.models.user import User

router = APIRouter(tags=["Web Board"])
templates = Jinja2Templates(directory="app/templates")

def get_link_id(link_obj) -> str:
    """Safely extracts string ID whether link_obj is a fetched document, a Beanie Link, or an ObjectId."""
    if hasattr(link_obj, "id"):
        return str(link_obj.id)
    if hasattr(link_obj, "ref"):
        return str(link_obj.ref.id)
    return str(link_obj)

async def get_user_boards(user: User) -> list[Board]:
    boards = await Board.find_all().to_list()
    user_boards = []
    for b in boards:
        await b.fetch_all_links()
        is_owner = b.owner_id and str(b.owner_id.id) == str(user.id)
        is_member = any(str(m.id) == str(user.id) for m in b.member_ids if m)
        if is_owner or is_member:
            user_boards.append(b)
    return user_boards

@router.get("/", response_class=HTMLResponse)
async def root_redirect():
    return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, current_user: User = Depends(get_current_user_web)):
    user_boards = await get_user_boards(current_user)
    if user_boards:
        return RedirectResponse(url=f"/board/{user_boards[0].id}", status_code=status.HTTP_303_SEE_OTHER)
    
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

@router.get("/board/{board_id}", response_class=HTMLResponse)
async def get_board_view(
    request: Request,
    board_id: str,
    q: Optional[str] = None,
    priority: Optional[str] = None,
    assignee_id: Optional[str] = None,
    current_user: User = Depends(get_current_user_web)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    
    await board.fetch_all_links()
    user_boards = await get_user_boards(current_user)
    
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

    # Available team members for assignment
    all_users = await User.find_all().to_list()

    return templates.TemplateResponse(
        request=request,
        name="board/index.html",
        context={
            "current_user": current_user,
            "active_board": board,
            "user_boards": user_boards,
            "columns_data": columns_data,
            "all_users": all_users,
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
    current_user: User = Depends(get_current_user_web)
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
    current_user: User = Depends(get_current_user_web)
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

# Edit Board Title
@router.post("/board/{board_id}/title")
async def update_board_title_web(
    board_id: str,
    title: str = Form(...),
    current_user: User = Depends(get_current_user_web)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    
    board.title = title
    await board.save()
    return HTMLResponse(content=f'<h1 class="text-xl font-bold text-slate-100 cursor-pointer" hx-get="/board/{board_id}" hx-target="body">{board.title}</h1>')

# Update Board Settings
@router.post("/board/{board_id}/settings")
async def update_board_settings_web(
    board_id: str,
    title: str = Form(...),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user_web)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    
    board.title = title
    board.description = description
    await board.save()
    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)

# Delete Board Web
@router.delete("/board/{board_id}")
async def delete_board_web(board_id: str, current_user: User = Depends(get_current_user_web)):
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Board not found")
    
    columns = await Column.find(Column.board_id.id == board.id).to_list()
    for col in columns:
        cards = await Card.find(Card.column_id.id == col.id).to_list()
        for card in cards:
            await card.delete()
        await col.delete()

    await board.delete()
    return Response(headers={"HX-Redirect": "/dashboard"})

# Column Actions
@router.post("/columns/create")
async def create_column_web(
    request: Request,
    board_id: str = Form(...),
    title: str = Form(...),
    current_user: User = Depends(get_current_user_web)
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
async def delete_column_web(column_id: str, current_user: User = Depends(get_current_user_web)):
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

# Card Quick Create Action
@router.post("/cards/create-quick")
async def create_card_quick_web(
    request: Request,
    board_id: str = Form(...),
    column_id: str = Form(...),
    title: str = Form(...),
    current_user: User = Depends(get_current_user_web)
):
    try:
        board = await Board.get(PydanticObjectId(board_id))
        col = await Column.get(PydanticObjectId(column_id))
    except Exception:
        board = col = None

    if not board or not col:
        raise HTTPException(status_code=404, detail="Board or Column not found")
    
    existing = await Card.find(Card.column_id.id == col.id).to_list()
    card = Card(
        board_id=board,
        column_id=col,
        title=title,
        priority=PriorityEnum.MEDIUM,
        order=len(existing)
    )
    await card.insert()
    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)

# Card Detail Modal HTML Fetch
@router.get("/cards/{card_id}/modal", response_class=HTMLResponse)
async def card_modal_web(request: Request, card_id: str, current_user: User = Depends(get_current_user_web)):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    
    await card.fetch_all_links()
    board = card.board_id
    await board.fetch_all_links()
    
    all_users = await User.find_all().to_list()

    completed_count = sum(1 for item in card.checklist if item.completed)
    total_count = len(card.checklist)
    progress_percentage = int((completed_count / total_count * 100)) if total_count > 0 else 0

    return templates.TemplateResponse(
        request=request,
        name="partials/card_modal.html",
        context={
            "card": card,
            "board": board,
            "all_users": all_users,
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
    current_user: User = Depends(get_current_user_web)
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
                card.assignee_id = await User.get(PydanticObjectId(assignee_id))
            except Exception:
                card.assignee_id = None

    await card.save()
    board_id = get_link_id(card.board_id)

    if request.headers.get("HX-Request"):
        return Response(headers={"HX-Redirect": f"/board/{board_id}"})
    return RedirectResponse(url=f"/board/{board_id}", status_code=status.HTTP_303_SEE_OTHER)

@router.delete("/cards/{card_id}")
async def delete_card_web(card_id: str, current_user: User = Depends(get_current_user_web)):
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    
    board_id = get_link_id(card.board_id)
    await card.delete()
    return Response(headers={"HX-Redirect": f"/board/{board_id}"})

# Checklist Item HTMX actions
@router.post("/cards/{card_id}/checklist/add", response_class=HTMLResponse)
async def add_checklist_web(request: Request, card_id: str, text: str = Form(...), current_user: User = Depends(get_current_user_web)):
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
async def toggle_checklist_web(request: Request, card_id: str, item_id: str, current_user: User = Depends(get_current_user_web)):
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
async def delete_checklist_web(request: Request, card_id: str, item_id: str, current_user: User = Depends(get_current_user_web)):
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
