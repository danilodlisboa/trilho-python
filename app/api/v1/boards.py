from typing import List
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.v1.deps import get_current_user
from app.models.board import Board
from app.models.column import Column
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.board import BoardCreate, BoardOut, BoardUpdate

router = APIRouter(prefix="/boards", tags=["Boards"])

def user_to_out(user: User) -> UserOut:
    return UserOut(
        id=str(user.id),
        name=user.name,
        email=user.email,
        avatar_url=user.avatar_url
    )

async def board_to_out(board: Board) -> BoardOut:
    await board.fetch_all_links()
    owner = board.owner_id
    members = board.member_ids or []
    return BoardOut(
        id=str(board.id),
        title=board.title,
        description=board.description,
        owner=user_to_out(owner),
        members=[user_to_out(m) for m in members if m],
        created_at=board.created_at
    )

@router.get("/", response_model=List[BoardOut])
async def list_boards(current_user: User = Depends(get_current_user)):
    """Lists all boards owned by or shared with the current user."""
    boards = await Board.find_all().to_list()
    user_boards = []
    for b in boards:
        await b.fetch_all_links()
        is_owner = b.owner_id and str(b.owner_id.id) == str(current_user.id)
        is_member = any(str(m.id) == str(current_user.id) for m in b.member_ids if m)
        if is_owner or is_member:
            user_boards.append(await board_to_out(b))
    return user_boards

@router.post("/", response_model=BoardOut, status_code=status.HTTP_201_CREATED)
async def create_board(board_in: BoardCreate, current_user: User = Depends(get_current_user)):
    """Creates a new board and initializes default columns ("To Do", "In Progress", "In Review", "Done")."""
    board = Board(
        title=board_in.title,
        description=board_in.description,
        owner_id=current_user,
        member_ids=[current_user]
    )
    await board.insert()

    default_columns = ["To Do", "In Progress", "In Review", "Done"]
    for idx, col_name in enumerate(default_columns):
        col = Column(
            board_id=board,
            title=col_name,
            order=idx
        )
        await col.insert()

    return await board_to_out(board)

@router.get("/{board_id}", response_model=BoardOut)
async def get_board(board_id: str, current_user: User = Depends(get_current_user)):
    """Retrieves board details."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")
    
    return await board_to_out(board)

@router.put("/{board_id}", response_model=BoardOut)
async def update_board(board_id: str, board_in: BoardUpdate, current_user: User = Depends(get_current_user)):
    """Updates board title or description."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")
    
    if board_in.title is not None:
        board.title = board_in.title
    if board_in.description is not None:
        board.description = board_in.description
    
    await board.save()
    return await board_to_out(board)

@router.delete("/{board_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_board(board_id: str, current_user: User = Depends(get_current_user)):
    """Deletes a board and its associated columns and cards."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")
    
    # Delete associated columns & cards
    columns = await Column.find(Column.board_id.id == board.id).to_list()
    for col in columns:
        await col.delete()
    
    await board.delete()
    return None
