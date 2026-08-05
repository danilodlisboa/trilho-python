from datetime import datetime
from typing import List, Optional
from beanie import PydanticObjectId
from fastapi import HTTPException, status
from app.models.board import Board
from app.models.card import Card, PriorityEnum
from app.models.column import Column
from app.models.custom_field import CustomFieldDefinition, CustomFieldValue
from app.models.user import User
from app.services.board_service import get_board_or_404


async def get_card_by_id(card_id: str) -> Optional[Card]:
    """Helper to fetch a Card document by string ID or PydanticObjectId."""
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        return None
    if card:
        await card.fetch_all_links()
    return card


async def get_card_or_404(card_id: str) -> Card:
    """Helper to fetch a Card document or raise 404 HTTPException."""
    card = await get_card_by_id(card_id)
    if not card:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Card not found")
    return card


async def create_card(
    board_id: str,
    column_id: str,
    title: str,
    description: Optional[str],
    priority: PriorityEnum,
    due_date: Optional[datetime],
    assignee_id: Optional[str],
    current_user: User
) -> Card:
    """Creates a new card inside a column, validating assignee membership and auto-attaching board default custom fields."""
    board = await get_board_or_404(board_id)

    try:
        column = await Column.get(PydanticObjectId(column_id))
    except Exception:
        column = None

    if not column or str(column.board_id.id) != str(board.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target column not found on this board")

    # Validate assignee if provided
    assignee_user: Optional[User] = None
    if assignee_id and assignee_id.strip():
        try:
            assignee_user = await User.get(PydanticObjectId(assignee_id.strip()))
        except Exception:
            assignee_user = None

        if not assignee_user or not any(m and str(m.id) == str(assignee_user.id) for m in board.member_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assignee must be an accepted member of this board"
            )

    # Attach active default custom fields for this board
    default_cf_defs = await CustomFieldDefinition.find(
        CustomFieldDefinition.board_id.id == board.id,
        CustomFieldDefinition.is_default == True
    ).to_list()

    initial_custom_fields: List[CustomFieldValue] = [
        CustomFieldValue(
            field_id=str(cf.id),
            name=cf.name,
            field_type=cf.field_type,
            value=cf.default_value,
            options=cf.options
        )
        for cf in default_cf_defs
    ]

    existing_cards = await Card.find(Card.column_id.id == column.id).to_list()
    card = Card(
        column_id=column,
        board_id=board,
        title=title.strip(),
        description=description.strip() if description else None,
        priority=priority,
        due_date=due_date,
        assignee_id=assignee_user,
        custom_fields=initial_custom_fields,
        order=len(existing_cards)
    )
    await card.insert()
    await card.fetch_all_links()
    return card


async def move_card(
    card_id: str,
    target_column_id: str,
    position: int,
    current_user: User
) -> Card:
    """Moves a card to a new column or reorders position index within the same column."""
    card = await get_card_or_404(card_id)

    try:
        target_column = await Column.get(PydanticObjectId(target_column_id))
    except Exception:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target column not found")

    card.column_id = target_column
    card.order = max(0, position)
    await card.save()
    await card.fetch_all_links()
    return card


async def update_card(
    card_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    priority: Optional[PriorityEnum] = None,
    due_date: Optional[datetime] = None,
    assignee_id: Optional[str] = None,
    custom_fields_data: Optional[dict] = None,
    current_user: User = None
) -> Card:
    """Updates card attributes and custom field values."""
    card = await get_card_or_404(card_id)
    board = await get_board_or_404(str(card.board_id.id))

    if title is not None:
        card.title = title.strip()
    if description is not None:
        card.description = description.strip() if description else None
    if priority is not None:
        card.priority = priority
    if due_date is not None:
        card.due_date = due_date

    # Validate assignee if passed
    if assignee_id is not None:
        if assignee_id.strip():
            try:
                assignee_user = await User.get(PydanticObjectId(assignee_id.strip()))
            except Exception:
                assignee_user = None

            if not assignee_user or not any(m and str(m.id) == str(assignee_user.id) for m in board.member_ids):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Assignee must be an accepted member of this board"
                )
            card.assignee_id = assignee_user
        else:
            card.assignee_id = None

    # Update custom field values if provided
    if custom_fields_data:
        updated_cfs: List[CustomFieldValue] = []
        board_defs = await CustomFieldDefinition.find(CustomFieldDefinition.board_id.id == board.id).to_list()
        def_map = {str(d.id): d for d in board_defs}

        for field_id, val in custom_fields_data.items():
            if field_id in def_map:
                cf_def = def_map[field_id]
                updated_cfs.append(
                    CustomFieldValue(
                        field_id=str(cf_def.id),
                        name=cf_def.name,
                        field_type=cf_def.field_type,
                        value=str(val).strip() if val is not None and str(val).strip() != "" else None,
                        options=cf_def.options
                    )
                )
        card.custom_fields = updated_cfs

    await card.save()
    await card.fetch_all_links()
    return card


async def delete_card(card_id: str, current_user: User) -> bool:
    """Deletes a card document."""
    card = await get_card_or_404(card_id)
    await card.delete()
    return True
