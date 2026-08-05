from typing import Optional
from beanie import PydanticObjectId
from fastapi import HTTPException, Request, status
from app.core.security import decode_access_token
from app.models.user import User


async def get_current_user(request: Request) -> User:
    """Dependency that retrieves the current authenticated user from cookie or Authorization header."""
    token: Optional[str] = request.cookies.get("trilho_access_token")

    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

    is_json_client = (
        "application/json" in request.headers.get("accept", "") or
        "application/json" in request.headers.get("content-type", "") or
        request.headers.get("Authorization") is not None
    )

    def raise_unauthenticated():
        if is_json_client:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Bearer"}
            )
        raise HTTPException(
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
            headers={"Location": "/login"}
        )

    if not token:
        raise_unauthenticated()

    payload = decode_access_token(token)
    if not payload:
        raise_unauthenticated()

    user_id = payload.get("sub")
    if not user_id:
        raise_unauthenticated()

    try:
        user = await User.get(PydanticObjectId(user_id))
    except Exception:
        user = None

    if not user or not user.is_verified:
        raise_unauthenticated()

    return user
