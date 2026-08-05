from typing import List
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.v1.auth import get_current_user
from app.models.board import Board
from app.models.card import Card
from app.models.custom_field import CustomFieldDefinition, CustomFieldValue
from app.models.user import User
from app.schemas.custom_field import CustomFieldCreate, CustomFieldDefaultUpdate, CustomFieldResponse, CustomFieldValueSchema

router = APIRouter(prefix="/custom-fields", tags=["Custom Fields"])


def get_link_id(link_obj) -> str:
    if hasattr(link_obj, "id"):
        return str(link_obj.id)
    if hasattr(link_obj, "ref"):
        return str(link_obj.ref.id)
    return str(link_obj)


async def check_board_access(board_id: str, user: User) -> Board:
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")

    await board.fetch_all_links()
    is_owner = board.owner_id and str(board.owner_id.id) == str(user.id)
    is_member = any(str(m.id) == str(user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        raise HTTPException(status_code=403, detail="Forbidden: Access denied to this board")
    return board


@router.get("", response_model=List[CustomFieldResponse])
async def list_custom_fields(
    board_id: str,
    current_user: User = Depends(get_current_user)
):
    """List all custom field definitions belonging to a specific board."""
    board = await check_board_access(board_id, current_user)

    all_fields = await CustomFieldDefinition.find_all().to_list()
    board_fields = [f for f in all_fields if f.board_id and get_link_id(f.board_id) == str(board.id)]
    return [
        CustomFieldResponse(
            id=str(f.id),
            board_id=str(board.id),
            name=f.name,
            field_type=f.field_type,
            options=f.options,
            is_default=f.is_default,
            default_value=f.default_value,
            created_at=f.created_at
        )
        for f in board_fields
    ]


@router.post("", response_model=CustomFieldResponse, status_code=status.HTTP_201_CREATED)
async def create_custom_field(
    field_in: CustomFieldCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a new custom field definition for a board."""
    board = await check_board_access(field_in.board_id, current_user)

    field_def = CustomFieldDefinition(
        board_id=board,
        name=field_in.name,
        field_type=field_in.field_type,
        options=[opt.strip() for opt in field_in.options if opt.strip()] if field_in.field_type == "select" else [],
        is_default=field_in.is_default,
        default_value=field_in.default_value
    )
    await field_def.create()
    return CustomFieldResponse(
        id=str(field_def.id),
        board_id=str(board.id),
        name=field_def.name,
        field_type=field_def.field_type,
        options=field_def.options,
        is_default=field_def.is_default,
        default_value=field_def.default_value,
        created_at=field_def.created_at
    )


@router.post("/cards/{card_id}/attach/{field_id}", response_model=List[CustomFieldValueSchema])
async def attach_custom_field_to_card(
    card_id: str,
    field_id: str,
    current_user: User = Depends(get_current_user)
):
    """Attach a custom field definition to a card."""
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    await card.fetch_all_links()
    board = await check_board_access(str(card.board_id.id), current_user)

    try:
        field_def = await CustomFieldDefinition.get(PydanticObjectId(field_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Custom field not found")

    if not field_def:
        raise HTTPException(status_code=404, detail="Custom field not found")

    await field_def.fetch_all_links()
    if get_link_id(field_def.board_id) != str(board.id):
        raise HTTPException(status_code=400, detail="Custom field definition does not belong to this board")

    # Check if already attached
    if any(cf.field_id == str(field_def.id) for cf in card.custom_fields):
        return [
            CustomFieldValueSchema(
                field_id=cf.field_id,
                name=cf.name,
                field_type=cf.field_type,
                value=cf.value,
                options=cf.options
            )
            for cf in card.custom_fields
        ]

    new_val = CustomFieldValue(
        field_id=str(field_def.id),
        name=field_def.name,
        field_type=field_def.field_type,
        value=None,
        options=field_def.options
    )
    card.custom_fields.append(new_val)
    await card.save()

    return [
        CustomFieldValueSchema(
            field_id=cf.field_id,
            name=cf.name,
            field_type=cf.field_type,
            value=cf.value,
            options=cf.options
        )
        for cf in card.custom_fields
    ]


@router.delete("/cards/{card_id}/detach/{field_id}", response_model=List[CustomFieldValueSchema])
async def detach_custom_field_from_card(
    card_id: str,
    field_id: str,
    current_user: User = Depends(get_current_user)
):
    """Detach a custom field from a card."""
    try:
        card = await Card.get(PydanticObjectId(card_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Card not found")
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    await card.fetch_all_links()
    await check_board_access(str(card.board_id.id), current_user)

    card.custom_fields = [cf for cf in card.custom_fields if cf.field_id != field_id]
    await card.save()

    return [
        CustomFieldValueSchema(
            field_id=cf.field_id,
            name=cf.name,
            field_type=cf.field_type,
            value=cf.value,
            options=cf.options
        )
        for cf in card.custom_fields
    ]


@router.patch("/{field_id}/default", response_model=CustomFieldResponse)
async def update_custom_field_default(
    field_id: str,
    update_in: CustomFieldDefaultUpdate,
    current_user: User = Depends(get_current_user)
):
    """Update is_default and default_value for a custom field definition."""
    try:
        field_def = await CustomFieldDefinition.get(PydanticObjectId(field_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Custom field definition not found")
    if not field_def:
        raise HTTPException(status_code=404, detail="Custom field definition not found")

    await field_def.fetch_all_links()
    board = await check_board_access(get_link_id(field_def.board_id), current_user)

    field_def.is_default = update_in.is_default
    field_def.default_value = update_in.default_value.strip() if update_in.default_value else None
    await field_def.save()

    return CustomFieldResponse(
        id=str(field_def.id),
        board_id=str(board.id),
        name=field_def.name,
        field_type=field_def.field_type,
        options=field_def.options,
        is_default=field_def.is_default,
        default_value=field_def.default_value,
        created_at=field_def.created_at
    )
