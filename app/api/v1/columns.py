from typing import List
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.v1.deps import get_current_user
from app.models.board import Board
from app.models.card import Card
from app.models.column import Column
from app.models.user import User
from app.schemas.column import ColumnCreate, ColumnMove, ColumnOut, ColumnUpdate

router = APIRouter(prefix="/columns", tags=["Columns"])

@router.get("/", response_model=List[ColumnOut])
async def list_columns(board_id: str, current_user: User = Depends(get_current_user)):
    """Lists all columns for a specific board sorted by order."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")
    
    columns = await Column.find(Column.board_id.id == board.id).sort(Column.order).to_list()
    return [
        ColumnOut(
            id=str(col.id),
            board_id=str(board.id),
            title=col.title,
            order=col.order,
            created_at=col.created_at
        )
        for col in columns
    ]


@router.post("/", response_model=ColumnOut, status_code=status.HTTP_201_CREATED)
async def create_column(column_in: ColumnCreate, current_user: User = Depends(get_current_user)):
    """Creates a new column on a board."""
    try:
        board = await Board.get(PydanticObjectId(column_in.board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")
    
    existing_cols = await Column.find(Column.board_id.id == board.id).to_list()
    next_order = len(existing_cols)

    col = Column(
        board_id=board,
        title=column_in.title,
        order=next_order
    )
    await col.insert()
    return ColumnOut(
        id=str(col.id),
        board_id=str(board.id),
        title=col.title,
        order=col.order,
        created_at=col.created_at
    )

@router.put("/{column_id}", response_model=ColumnOut)
async def update_column(column_id: str, column_in: ColumnUpdate, current_user: User = Depends(get_current_user)):
    """Updates column title or order."""
    try:
        col = await Column.get(PydanticObjectId(column_id))
    except Exception:
        col = None
    if not col:
        raise HTTPException(status_code=404, detail="Column not found")
    
    if column_in.title is not None:
        col.title = column_in.title
    if column_in.order is not None:
        col.order = column_in.order
    
    await col.save()
    await col.fetch_all_links()
    return ColumnOut(
        id=str(col.id),
        board_id=str(col.board_id.id),
        title=col.title,
        order=col.order,
        created_at=col.created_at
    )

@router.patch("/{column_id}/move", response_model=ColumnOut)
async def move_column(column_id: str, move_in: ColumnMove, current_user: User = Depends(get_current_user)):
    """Moves a column and updates order index across board columns (for Drag-and-Drop)."""
    try:
        col = await Column.get(PydanticObjectId(column_id))
    except Exception:
        col = None
    if not col:
        raise HTTPException(status_code=404, detail="Column not found")

    col.order = move_in.new_order
    await col.save()

    # Re-index board columns
    await col.fetch_all_links()
    board_cols = await Column.find(Column.board_id.id == col.board_id.id).sort(Column.order).to_list()
    for idx, c in enumerate(board_cols):
        if c.id != col.id:
            if idx >= move_in.new_order:
                c.order = idx + 1
            else:
                c.order = idx
            await c.save()

    return ColumnOut(
        id=str(col.id),
        board_id=str(col.board_id.id),
        title=col.title,
        order=col.order,
        created_at=col.created_at
    )

@router.delete("/{column_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_column(column_id: str, current_user: User = Depends(get_current_user)):
    """Deletes a column and all its cards."""
    try:
        col = await Column.get(PydanticObjectId(column_id))
    except Exception:
        col = None
    if not col:
        raise HTTPException(status_code=404, detail="Column not found")
    
    # Delete cards in this column
    cards = await Card.find(Card.column_id.id == col.id).to_list()
    for card in cards:
        await card.delete()
    
    await col.delete()
    return None
