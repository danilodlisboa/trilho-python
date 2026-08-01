from typing import List
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.v1.deps import get_current_user
from app.models.board import Board, BoardInvitation
from app.models.column import Column
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.board import BoardCreate, BoardInvitationOut, BoardInviteIn, BoardOut, BoardUpdate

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
    invitations_out = [
        BoardInvitationOut(
            id=inv.id,
            email=inv.email,
            status=inv.status,
            invited_by=inv.invited_by,
            created_at=inv.created_at
        ) for inv in board.invitations
    ]
    return BoardOut(
        id=str(board.id),
        title=board.title,
        description=board.description,
        owner=user_to_out(owner),
        members=[user_to_out(m) for m in members if m],
        invitations=invitations_out,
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

@router.get("/invitations/pending", response_model=List[BoardOut])
async def list_pending_invitations(current_user: User = Depends(get_current_user)):
    """Lists boards where current user has a pending invitation."""
    boards = await Board.find_all().to_list()
    pending_boards = []
    user_email = current_user.email.lower()
    for b in boards:
        await b.fetch_all_links()
        has_pending = any(
            inv.email.lower() == user_email and inv.status == "pending"
            for inv in b.invitations
        )
        if has_pending:
            pending_boards.append(await board_to_out(b))
    return pending_boards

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
    
    await board.fetch_all_links()
    is_owner = board.owner_id and str(board.owner_id.id) == str(current_user.id)
    is_member = any(str(m.id) == str(current_user.id) for m in board.member_ids if m)
    if not is_owner and not is_member:
        raise HTTPException(status_code=403, detail="Access denied. You are not a member of this board")

    return await board_to_out(board)

@router.put("/{board_id}", response_model=BoardOut)
async def update_board(board_id: str, board_in: BoardUpdate, current_user: User = Depends(get_current_user)):
    """Updates board title or description (Board owner only)."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")
    
    await board.fetch_all_links()
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Only board owner can edit this board")

    if board_in.title is not None:
        board.title = board_in.title
    if board_in.description is not None:
        board.description = board_in.description
    
    await board.save()
    return await board_to_out(board)

@router.delete("/{board_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_board(board_id: str, current_user: User = Depends(get_current_user)):
    """Deletes a board and its associated columns and cards (Board owner only)."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")
    
    await board.fetch_all_links()
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Only board owner can delete this board")

    # Delete associated columns & cards
    columns = await Column.find(Column.board_id.id == board.id).to_list()
    for col in columns:
        await col.delete()
    
    await board.delete()
    return None

@router.post("/{board_id}/invitations", response_model=BoardOut)
async def invite_member(
    board_id: str,
    invite_in: BoardInviteIn,
    current_user: User = Depends(get_current_user)
):
    """Invites a user to a board by email (Board owner only)."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")
    
    await board.fetch_all_links()
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Only board owner can send invitations")

    email = invite_in.email.strip().lower()
    
    if board.owner_id and board.owner_id.email.lower() == email:
        raise HTTPException(status_code=400, detail="Owner is already a board member")

    for m in board.member_ids:
        if m and m.email.lower() == email:
            raise HTTPException(status_code=400, detail="User is already a board member")

    for inv in board.invitations:
        if inv.email.lower() == email and inv.status == "pending":
            raise HTTPException(status_code=400, detail="Invitation already sent to this email")

    new_inv = BoardInvitation(email=email, status="pending", invited_by=str(current_user.id))
    board.invitations.append(new_inv)
    await board.save()
    return await board_to_out(board)

@router.post("/{board_id}/invitations/accept", response_model=BoardOut)
async def accept_invitation(
    board_id: str,
    current_user: User = Depends(get_current_user)
):
    """Accepts a pending invitation to a board."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")

    await board.fetch_all_links()
    user_email = current_user.email.lower()
    
    target_inv = None
    for inv in board.invitations:
        if inv.email.lower() == user_email and inv.status == "pending":
            target_inv = inv
            break
            
    if not target_inv:
        raise HTTPException(status_code=404, detail="No pending invitation found for this board")

    target_inv.status = "accepted"
    if not any(str(m.id) == str(current_user.id) for m in board.member_ids if m):
        board.member_ids.append(current_user)

    await board.save()
    return await board_to_out(board)

@router.post("/{board_id}/invitations/decline", status_code=status.HTTP_200_OK)
async def decline_invitation(
    board_id: str,
    current_user: User = Depends(get_current_user)
):
    """Declines a pending invitation to a board."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")

    user_email = current_user.email.lower()
    board.invitations = [
        inv for inv in board.invitations
        if not (inv.email.lower() == user_email and inv.status == "pending")
    ]
    await board.save()
    return {"detail": "Invitation declined"}

@router.delete("/{board_id}/members/{identifier}", response_model=BoardOut)
async def remove_member_or_invite(
    board_id: str,
    identifier: str,
    current_user: User = Depends(get_current_user)
):
    """Removes a member or cancels a pending invitation (Board owner only)."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        board = None
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")

    await board.fetch_all_links()
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Only board owner can remove members")

    if identifier == str(board.owner_id.id):
        raise HTTPException(status_code=400, detail="Cannot remove board owner")

    board.member_ids = [m for m in board.member_ids if m and str(m.id) != identifier and m.email.lower() != identifier.lower()]
    board.invitations = [inv for inv in board.invitations if inv.id != identifier and inv.email.lower() != identifier.lower()]

    await board.save()
    return await board_to_out(board)
