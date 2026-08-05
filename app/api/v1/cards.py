import uuid
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.v1.deps import get_current_user
from app.models.board import Board
from app.models.card import Card, ChecklistItem
from app.models.column import Column
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.card import (
    CardCreate, CardMove, CardOut, CardUpdate,
    ChecklistItemCreate, ChecklistItemOut, ChecklistItemUpdate
)

router = APIRouter(prefix="/cards", tags=["Cards"])

def user_to_out(user: User | None) -> UserOut | None:
    if not user:
        return None
    return UserOut(
        id=str(user.id),
        name=user.name,
        email=user.email,
        avatar_url=user.avatar_url
    )

async def card_to_out(card: Card) -> CardOut:
    await card.fetch_all_links()
    board_id_str = str(card.board_id.id) if card.board_id else ""
    column_id_str = str(card.column_id.id) if card.column_id else ""
    assignee_out = user_to_out(card.assignee_id) if card.assignee_id else None

    checklist_out = [
        ChecklistItemOut(id=item.id, text=item.text, completed=item.completed)
        for item in card.checklist
    ]

    return CardOut(
        id=str(card.id),
        column_id=column_id_str,
        board_id=board_id_str,
        title=card.title,
        description=card.description,
        priority=card.priority,
        due_date=card.due_date,
        assignee=assignee_out,
        checklist=checklist_out,
        order=card.order,
        created_at=card.created_at
    )

async def is_valid_assignee(board: Board, user: User) -> bool:
    await board.fetch_all_links()
    is_owner = board.owner_id and str(board.owner_id.id) == str(user.id)
    is_accepted_member = any(str(m.id) == str(user.id) for m in board.member_ids if m)
    return is_owner or is_accepted_member

@router.post("/", response_model=CardOut, status_code=status.HTTP_201_CREATED)
async def create_card(card_in: CardCreate, current_user: User = Depends(get_current_user)):
    """Creates a new card in a specified column."""
    try:
        board = await Board.get(PydanticObjectId(card_in.board_id))
        col = await Column.get(PydanticObjectId(card_in.column_id))
    except Exception:
        board = col = None
    
    if not board or not col:
        raise HTTPException(status_code=404, detail="Board or Column not found")
    
    assignee = None
    if card_in.assignee_id:
        try:
            assignee = await User.get(PydanticObjectId(card_in.assignee_id))
        except Exception:
            assignee = None
        if assignee:
            if not await is_valid_assignee(board, assignee):
                raise HTTPException(status_code=400, detail="Assignee must be an accepted board member")

    existing_cards = await Card.find(Card.column_id.id == col.id).to_list()
    next_order = len(existing_cards)

    from app.models.custom_field import CustomFieldDefinition, CustomFieldValue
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
        title=card_in.title,
        description=card_in.description,
        priority=card_in.priority,
        due_date=card_in.due_date,
        assignee_id=assignee,
        custom_fields=initial_custom_fields,
        order=next_order
    )
    await card.insert()
    return await card_to_out(card)

@router.put("/{card_id}", response_model=CardOut)
async def update_card(card_id: str, card_in: CardUpdate, current_user: User = Depends(get_current_user)):
    """Updates card fields (title, description, priority, due date, assignee)."""
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        card = None
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")
    
    if card_in.title is not None:
        card.title = card_in.title
    if card_in.description is not None:
        card.description = card_in.description
    if card_in.priority is not None:
        card.priority = card_in.priority
    if card_in.due_date is not None:
        card.due_date = card_in.due_date
    if card_in.assignee_id is not None:
        if card_in.assignee_id == "" or card_in.assignee_id == "none":
            card.assignee_id = None
        else:
            try:
                candidate = await User.get(PydanticObjectId(card_in.assignee_id))
            except Exception:
                candidate = None
            if candidate:
                await card.fetch_all_links()
                board = card.board_id
                if board:
                    await board.fetch_all_links()
                    if not await is_valid_assignee(board, candidate):
                        raise HTTPException(status_code=400, detail="Assignee must be an accepted board member")
                    card.assignee_id = candidate
            else:
                card.assignee_id = None
    
    await card.save()
    return await card_to_out(card)

@router.patch("/{card_id}/move", response_model=CardOut)
async def move_card(card_id: str, move_in: CardMove, current_user: User = Depends(get_current_user)):
    """Moves a card to a target column and updates order index (for Drag-and-Drop)."""
    try:
        card = await Card.get(PydanticObjectId(card_id))
        target_column = await Column.get(PydanticObjectId(move_in.target_column_id))
    except Exception:
        card = target_column = None
    
    if not card or not target_column:
        raise HTTPException(status_code=404, detail="Card or Target Column not found")

    card.column_id = target_column
    card.order = move_in.new_order
    await card.save()

    # Re-index target column cards
    col_cards = await Card.find(Card.column_id.id == target_column.id).sort(Card.order).to_list()
    for idx, c in enumerate(col_cards):
        if c.id != card.id:
            if idx >= move_in.new_order:
                c.order = idx + 1
            else:
                c.order = idx
            await c.save()

    return await card_to_out(card)

@router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_card(card_id: str, current_user: User = Depends(get_current_user)):
    """Deletes a card."""
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        card = None
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")
    
    await card.delete()
    return None

# Checklist sub-task endpoints
@router.post("/{card_id}/checklist", response_model=CardOut)
async def add_checklist_item(card_id: str, item_in: ChecklistItemCreate, current_user: User = Depends(get_current_user)):
    """Adds a sub-task item to a card's checklist."""
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        card = None
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")
    
    new_item = ChecklistItem(id=str(uuid.uuid4()), text=item_in.text, completed=False)
    card.checklist.append(new_item)
    await card.save()
    return await card_to_out(card)

@router.patch("/{card_id}/checklist/{item_id}", response_model=CardOut)
async def update_checklist_item(card_id: str, item_id: str, item_in: ChecklistItemUpdate, current_user: User = Depends(get_current_user)):
    """Updates a checklist item (toggles completion state or edits text)."""
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        card = None
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")
    
    found = False
    for item in card.checklist:
        if item.id == item_id:
            if item_in.text is not None:
                item.text = item_in.text
            if item_in.completed is not None:
                item.completed = item_in.completed
            found = True
            break
    
    if not found:
        raise HTTPException(status_code=404, detail="Checklist item not found")

    await card.save()
    return await card_to_out(card)

@router.delete("/{card_id}/checklist/{item_id}", response_model=CardOut)
async def delete_checklist_item(card_id: str, item_id: str, current_user: User = Depends(get_current_user)):
    """Deletes a checklist item from a card."""
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        card = None
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")
    
    card.checklist = [item for item in card.checklist if item.id != item_id]
    await card.save()
    return await card_to_out(card)
