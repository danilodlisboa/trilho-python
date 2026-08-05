from typing import List
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.v1.auth import get_current_user
from app.models.card import Card
from app.models.custom_field import CustomFieldDefinition, CustomFieldValue
from app.models.user import User
from app.schemas.custom_field import CustomFieldCreate, CustomFieldResponse, CustomFieldValueSchema

router = APIRouter(prefix="/custom-fields", tags=["Custom Fields"])


def get_link_id(link_obj) -> str:
    if hasattr(link_obj, "id"):
        return str(link_obj.id)
    if hasattr(link_obj, "ref"):
        return str(link_obj.ref.id)
    return str(link_obj)


@router.get("", response_model=List[CustomFieldResponse])
async def list_custom_fields(current_user: User = Depends(get_current_user)):
    """List all custom field definitions owned by current user."""
    all_fields = await CustomFieldDefinition.find_all().to_list()
    user_fields = [f for f in all_fields if f.user_id and get_link_id(f.user_id) == str(current_user.id)]
    return [
        CustomFieldResponse(
            id=str(f.id),
            name=f.name,
            field_type=f.field_type,
            options=f.options,
            created_at=f.created_at
        )
        for f in user_fields
    ]


@router.post("", response_model=CustomFieldResponse, status_code=status.HTTP_201_CREATED)
async def create_custom_field(
    field_in: CustomFieldCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a new custom field definition for current user."""
    field_def = CustomFieldDefinition(
        user_id=current_user,
        name=field_in.name,
        field_type=field_in.field_type,
        options=[opt.strip() for opt in field_in.options if opt.strip()] if field_in.field_type == "select" else []
    )
    await field_def.create()
    return CustomFieldResponse(
        id=str(field_def.id),
        name=field_def.name,
        field_type=field_def.field_type,
        options=field_def.options,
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

    try:
        field_def = await CustomFieldDefinition.get(PydanticObjectId(field_id))
    except Exception:
        raise HTTPException(status_code=404, detail="Custom field not found")

    if not field_def or get_link_id(field_def.user_id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Forbidden: Custom field does not belong to current user")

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
