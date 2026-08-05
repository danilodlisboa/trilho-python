from typing import List, Optional
from beanie import PydanticObjectId
from fastapi import HTTPException, status
from app.models.custom_field import CustomFieldDefinition, CustomFieldType
from app.models.user import User
from app.services.board_service import get_board_or_404


async def get_custom_field_by_id(field_id: str) -> Optional[CustomFieldDefinition]:
    """Helper to fetch a CustomFieldDefinition by ID."""
    try:
        cf = await CustomFieldDefinition.get(PydanticObjectId(field_id))
    except Exception:
        return None
    if cf:
        await cf.fetch_all_links()
    return cf


async def get_custom_field_or_404(field_id: str) -> CustomFieldDefinition:
    """Helper to fetch a CustomFieldDefinition or raise 404 HTTPException."""
    cf = await get_custom_field_by_id(field_id)
    if not cf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Custom field definition not found")
    return cf


async def create_custom_field(
    board_id: str,
    name: str,
    field_type: CustomFieldType,
    options: Optional[List[str]],
    is_default: bool,
    default_value: Optional[str],
    current_user: User
) -> CustomFieldDefinition:
    """Creates a new board-scoped custom field definition."""
    board = await get_board_or_404(board_id)

    # Check for duplicate name on same board
    existing = await CustomFieldDefinition.find_one(
        CustomFieldDefinition.board_id.id == board.id,
        CustomFieldDefinition.name == name.strip()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A custom field with this name already exists on this board"
        )

    field_def = CustomFieldDefinition(
        board_id=board,
        name=name.strip(),
        field_type=field_type,
        options=[opt.strip() for opt in options if opt.strip()] if options else [],
        is_default=is_default,
        default_value=default_value.strip() if default_value else None
    )
    await field_def.insert()
    await field_def.fetch_all_links()
    return field_def


async def toggle_default_field(
    field_id: str,
    is_default: bool,
    default_value: Optional[str],
    current_user: User
) -> CustomFieldDefinition:
    """Updates field default status and default value."""
    cf = await get_custom_field_or_404(field_id)
    cf.is_default = is_default
    cf.default_value = default_value.strip() if default_value else None
    await cf.save()
    return cf


async def delete_custom_field(field_id: str, current_user: User) -> bool:
    """Deletes a custom field definition."""
    cf = await get_custom_field_or_404(field_id)
    await cf.delete()
    return True


async def save_default_fields_for_board(board_id: str, form_data: dict, current_user: User) -> List[CustomFieldDefinition]:
    """Updates active default status and default values for all custom fields of a board from form data."""
    board = await get_board_or_404(board_id)
    board_fields = await CustomFieldDefinition.find(CustomFieldDefinition.board_id.id == board.id).to_list()

    for field in board_fields:
        field_id = str(field.id)
        is_active = f"active_{field_id}" in form_data
        default_val = form_data.get(f"default_{field_id}", "")
        
        field.is_default = is_active
        field.default_value = default_val.strip() if is_active and default_val else None
        await field.save()

    return board_fields
