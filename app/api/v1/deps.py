from typing import Optional
from beanie import PydanticObjectId
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from app.core.security import decode_access_token
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

async def get_current_user_optional(
    request: Request,
    bearer_token: Optional[str] = Depends(oauth2_scheme)
) -> Optional[User]:
    """Retrieves current user if authenticated, returning None if unauthenticated."""
    token = bearer_token or request.cookies.get("trilho_access_token")
    if not token:
        return None
    
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        return None
    
    user_id = payload["sub"]
    try:
        user = await User.get(PydanticObjectId(user_id))
        return user
    except Exception:
        return None

async def get_current_user(
    request: Request,
    user: Optional[User] = Depends(get_current_user_optional)
) -> User:
    """Dependency for REST API routes returning 401 JSON error on unauthenticated access."""
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def get_current_user_web(
    user: Optional[User] = Depends(get_current_user_optional)
) -> User:
    """Dependency for Web UI routes redirecting unauthenticated browser users to /login."""
    if not user:
        raise HTTPException(
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
            headers={"Location": "/login"}
        )
    return user
