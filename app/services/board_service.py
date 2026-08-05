import uuid
from typing import List, Optional
from beanie import PydanticObjectId
from fastapi import HTTPException, status
from app.models.board import Board, BoardInvitation
from app.models.card import Card
from app.models.column import Column
from app.models.custom_field import CustomFieldDefinition
from app.models.user import User


async def get_board_by_id(board_id: str) -> Optional[Board]:
    """Helper to fetch a Board document by string ID or PydanticObjectId."""
    try:
        board = await Board.get(PydanticObjectId(board_id))
    except Exception:
        return None
    if board:
        await board.fetch_all_links()
    return board


async def get_board_or_404(board_id: str) -> Board:
    """Helper to fetch a Board document or raise 404 HTTPException."""
    board = await get_board_by_id(board_id)
    if not board:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Board not found")
    return board


async def create_board(title: str, description: Optional[str], owner: User) -> Board:
    """Creates a new Kanban board with initial default columns ('To Do', 'In Progress', 'In Review', 'Done')."""
    board = Board(
        title=title.strip(),
        description=description.strip() if description else None,
        owner_id=owner,
        member_ids=[owner],
        invitations=[]
    )
    await board.insert()

    # Populate initial default columns
    default_columns = ["To Do", "In Progress", "In Review", "Done"]
    for idx, col_title in enumerate(default_columns):
        column = Column(board_id=board, title=col_title, order=idx)
        await column.insert()

    await board.fetch_all_links()
    return board


async def delete_board(board_id: str, current_user: User) -> bool:
    """Cascade deletes a board, its columns, cards, and custom field definitions (Board owner only)."""
    board = await get_board_or_404(board_id)

    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only board owner can delete this board"
        )

    # 1. Delete associated CustomFieldDefinitions
    custom_fields = await CustomFieldDefinition.find(CustomFieldDefinition.board_id.id == board.id).to_list()
    for cf in custom_fields:
        await cf.delete()

    # 2. Delete associated Columns & Cards
    columns = await Column.find(Column.board_id.id == board.id).to_list()
    for col in columns:
        cards = await Card.find(Card.column_id.id == col.id).to_list()
        for card in cards:
            await card.delete()
        await col.delete()

    # 3. Delete Board document
    await board.delete()
    return True


async def update_board_title(board_id: str, title: str, current_user: User) -> Board:
    """Updates board title (Board owner only)."""
    board = await get_board_or_404(board_id)
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only board owner can modify this board"
        )

    board.title = title.strip()
    await board.save()
    return board


async def update_board_settings(board_id: str, title: str, description: Optional[str], current_user: User) -> Board:
    """Updates board title and description (Board owner only)."""
    board = await get_board_or_404(board_id)
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only board owner can modify this board"
        )

    board.title = title.strip()
    board.description = description.strip() if description else None
    await board.save()
    return board


async def invite_member(board_id: str, email: str, current_user: User) -> Board:
    """Invites a member to a board by email address (Board owner only)."""
    board = await get_board_or_404(board_id)
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only board owner can invite members"
        )

    email_clean = email.strip().lower()

    # Check if already an accepted member
    if any(m and m.email.lower() == email_clean for m in board.member_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already a member of this board"
        )

    # Check if already invited
    if any(inv.email.lower() == email_clean for inv in board.invitations):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already has a pending invitation"
        )

    invitation = BoardInvitation(
        id=str(uuid.uuid4()),
        email=email_clean,
        status="pending",
        invited_by=str(current_user.id)
    )
    board.invitations.append(invitation)
    await board.save()
    await board.fetch_all_links()
    return board


async def remove_member_or_invitation(board_id: str, identifier: str, current_user: User) -> Board:
    """Removes a member or pending invitation from a board (Board owner only)."""
    board = await get_board_or_404(board_id)
    if str(board.owner_id.id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only board owner can remove members"
        )

    # Cannot remove board owner
    if str(board.owner_id.id) == identifier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove board owner"
        )

    board.member_ids = [m for m in board.member_ids if m and str(m.id) != identifier and m.email.lower() != identifier.lower()]
    board.invitations = [inv for inv in board.invitations if inv.id != identifier and inv.email.lower() != identifier.lower()]
    await board.save()
    await board.fetch_all_links()
    return board


async def accept_invitation(board_id: str, user: User) -> Board:
    """Accepts a pending invitation for a board."""
    board = await get_board_or_404(board_id)

    invitation = next((inv for inv in board.invitations if inv.email.lower() == user.email.lower() and inv.status == "pending"), None)
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending invitation not found"
        )

    # Remove from invitations and add to member_ids
    board.invitations = [inv for inv in board.invitations if inv.id != invitation.id]
    if not any(m and str(m.id) == str(user.id) for m in board.member_ids):
        board.member_ids.append(user)

    await board.save()
    await board.fetch_all_links()
    return board


async def decline_invitation(board_id: str, user: User) -> Board:
    """Declines a pending invitation for a board."""
    board = await get_board_or_404(board_id)

    invitation = next((inv for inv in board.invitations if inv.email.lower() == user.email.lower() and inv.status == "pending"), None)
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending invitation not found"
        )

    board.invitations = [inv for inv in board.invitations if inv.id != invitation.id]
    await board.save()
    await board.fetch_all_links()
    return board
