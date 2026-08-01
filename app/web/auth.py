from typing import Optional
from fastapi import APIRouter, Form, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User

router = APIRouter(tags=["Web Auth"])
templates = Jinja2Templates(directory="app/templates")
_is_production = settings.ENVIRONMENT.lower() == "production"

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, error: Optional[str] = None):
    """Renders the login page."""
    return templates.TemplateResponse(
        request=request,
        name="auth/login.html",
        context={"error": error}
    )

@router.post("/login")
async def login_action(
    request: Request,
    email: str = Form(...),
    password: str = Form(...)
):
    """Processes login form submission and sets secure HTTP-only cookie."""
    user = await User.find_one(User.email == email)
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request=request,
            name="auth/login.html",
            context={"error": "Invalid email or password"},
            status_code=status.HTTP_401_UNAUTHORIZED
        )
    
    token = create_access_token(subject=str(user.id))
    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key="trilho_access_token",
        value=token,
        httponly=True,
        secure=_is_production,
        max_age=60 * 60 * 24,
        samesite="lax"
    )
    return response

@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request, error: Optional[str] = None):
    """Renders the registration page."""
    return templates.TemplateResponse(
        request=request,
        name="register.html" if False else "auth/register.html",
        context={"error": error}
    )

@router.post("/register")
async def register_action(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    """Processes user registration form submission."""
    existing_user = await User.find_one(User.email == email)
    if existing_user:
        return templates.TemplateResponse(
            request=request,
            name="auth/register.html",
            context={"error": "User with this email already exists"},
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    hashed = hash_password(password)
    user = User(
        name=name,
        email=email,
        password_hash=hashed,
        avatar_url=f"https://api.dicebear.com/7.x/avataaars/svg?seed={name}"
    )
    await user.insert()

    token = create_access_token(subject=str(user.id))
    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key="trilho_access_token",
        value=token,
        httponly=True,
        secure=_is_production,
        max_age=60 * 60 * 24,
        samesite="lax"
    )
    return response

@router.get("/logout")
async def logout_action():
    """Logs user out by clearing the HTTP-only cookie."""
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("trilho_access_token")
    return response
