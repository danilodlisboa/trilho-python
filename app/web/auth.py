from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Form, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.core.config import settings
from app.core.email import send_password_reset_email, send_verification_email
from app.core.security import (
    create_access_token,
    create_email_verification_token,
    create_password_reset_token,
    decode_email_verification_token,
    decode_password_reset_token,
    hash_password,
    verify_password,
)
from app.models.user import User

router = APIRouter(tags=["Web Auth"])
templates = Jinja2Templates(directory="app/templates")
_is_production = settings.ENVIRONMENT.lower() == "production"

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, error: Optional[str] = None, message: Optional[str] = None, unverified_email: Optional[str] = None):
    """Renders the login page."""
    return templates.TemplateResponse(
        request=request,
        name="auth/login.html",
        context={"error": error, "message": message, "unverified_email": unverified_email}
    )

@router.post("/login")
async def login_action(
    request: Request,
    email: str = Form(...),
    password: str = Form(...)
):
    """Processes login form submission and sets secure HTTP-only cookie."""
    user = await User.find_one(User.email == email.strip().lower())
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request=request,
            name="auth/login.html",
            context={"error": "Invalid email or password"},
            status_code=status.HTTP_401_UNAUTHORIZED
        )
    
    if not user.is_verified:
        return templates.TemplateResponse(
            request=request,
            name="auth/login.html",
            context={
                "error": "Your email address is not verified yet. Please check your inbox or click below to resend verification.",
                "unverified_email": user.email
            },
            status_code=status.HTTP_403_FORBIDDEN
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
        name="auth/register.html",
        context={"error": error}
    )

@router.post("/register")
async def register_action(
    request: Request,
    background_tasks: BackgroundTasks,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    """Processes user registration form submission and dispatches verification email."""
    email_clean = email.strip().lower()
    existing_user = await User.find_one(User.email == email_clean)
    if existing_user:
        return templates.TemplateResponse(
            request=request,
            name="auth/register.html",
            context={"error": "User with this email already exists"},
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    hashed = hash_password(password)
    user = User(
        name=name.strip(),
        email=email_clean,
        password_hash=hashed,
        avatar_url=f"https://api.dicebear.com/7.x/avataaars/svg?seed={name.strip()}",
        is_verified=False
    )
    await user.insert()

    token = create_email_verification_token(email_clean)
    verify_url = str(request.url_for("verify_email_page")) + f"?token={token}"
    background_tasks.add_task(send_verification_email, email_clean, verify_url)

    return templates.TemplateResponse(
        request=request,
        name="auth/register.html",
        context={
            "success_message": "Account created successfully! Please check your email to verify your account."
        }
    )

@router.get("/logout")
async def logout_action():
    """Logs user out by clearing the HTTP-only cookie."""
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("trilho_access_token")
    return response


# Password Recovery Web Routes
@router.get("/forgot-password", response_class=HTMLResponse)
async def forgot_password_page(request: Request, error: Optional[str] = None, message: Optional[str] = None):
    return templates.TemplateResponse(
        request=request,
        name="auth/forgot_password.html",
        context={"error": error, "message": message}
    )


@router.post("/forgot-password", response_class=HTMLResponse)
async def forgot_password_action(
    request: Request,
    background_tasks: BackgroundTasks,
    email: str = Form(...)
):
    email_clean = email.strip().lower()
    user = await User.find_one(User.email == email_clean)

    # Generic security message to prevent email enumeration
    success_msg = "If an account exists with this email, a password reset link has been sent."

    if user:
        token = create_password_reset_token(email_clean)
        reset_url = str(request.url_for("reset_password_page")) + f"?token={token}"
        background_tasks.add_task(send_password_reset_email, email_clean, reset_url)

    return templates.TemplateResponse(
        request=request,
        name="auth/forgot_password.html",
        context={"message": success_msg}
    )


@router.get("/reset-password", response_class=HTMLResponse)
async def reset_password_page(request: Request, token: Optional[str] = None, error: Optional[str] = None):
    if not token:
        return templates.TemplateResponse(
            request=request,
            name="auth/forgot_password.html",
            context={"error": "Password reset token is missing. Please request a new link."}
        )

    email = decode_password_reset_token(token)
    if not email:
        return templates.TemplateResponse(
            request=request,
            name="auth/forgot_password.html",
            context={"error": "Password reset link is invalid or has expired. Please request a new one."}
        )

    return templates.TemplateResponse(
        request=request,
        name="auth/reset_password.html",
        context={"token": token, "email": email, "error": error}
    )


@router.post("/reset-password", response_class=HTMLResponse)
async def reset_password_action(
    request: Request,
    token: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...)
):
    email = decode_password_reset_token(token)
    if not email:
        return templates.TemplateResponse(
            request=request,
            name="auth/forgot_password.html",
            context={"error": "Password reset link is invalid or has expired. Please request a new one."}
        )

    if password != confirm_password:
        return templates.TemplateResponse(
            request=request,
            name="auth/reset_password.html",
            context={"token": token, "email": email, "error": "Passwords do not match."}
        )

    if len(password) < 6:
        return templates.TemplateResponse(
            request=request,
            name="auth/reset_password.html",
            context={"token": token, "email": email, "error": "Password must be at least 6 characters long."}
        )

    user = await User.find_one(User.email == email)
    if not user:
        return templates.TemplateResponse(
            request=request,
            name="auth/forgot_password.html",
            context={"error": "User account not found."}
        )

    user.password_hash = hash_password(password)
    await user.save()

    return RedirectResponse(url="/login?message=Password+updated+successfully!+Please+log+in.", status_code=status.HTTP_303_SEE_OTHER)


# Email Verification Web Routes
@router.get("/verify-email", response_class=HTMLResponse)
async def verify_email_page(request: Request, token: Optional[str] = None):
    if not token:
        return templates.TemplateResponse(
            request=request,
            name="auth/resend_verification.html",
            context={"error": "Verification token is missing. Please request a new link."}
        )

    email = decode_email_verification_token(token)
    if not email:
        return templates.TemplateResponse(
            request=request,
            name="auth/resend_verification.html",
            context={"error": "Verification link is invalid or has expired. Please request a new one."}
        )

    user = await User.find_one(User.email == email)
    if not user:
        return templates.TemplateResponse(
            request=request,
            name="auth/resend_verification.html",
            context={"error": "User account not found."}
        )

    user.is_verified = True
    await user.save()

    access_token = create_access_token(subject=str(user.id))
    response = RedirectResponse(url="/dashboard?message=Email+verified+successfully!+Welcome+to+Trilho.", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key="trilho_access_token",
        value=access_token,
        httponly=True,
        secure=_is_production,
        max_age=60 * 60 * 24,
        samesite="lax"
    )
    return response


@router.get("/resend-verification", response_class=HTMLResponse)
async def resend_verification_page(request: Request, email: Optional[str] = None, error: Optional[str] = None):
    return templates.TemplateResponse(
        request=request,
        name="auth/resend_verification.html",
        context={"email": email, "error": error}
    )


@router.post("/resend-verification", response_class=HTMLResponse)
async def resend_verification_action(
    request: Request,
    background_tasks: BackgroundTasks,
    email: str = Form(...)
):
    email_clean = email.strip().lower()
    user = await User.find_one(User.email == email_clean)

    success_msg = "If an account exists with this email address and is not yet verified, a new verification link has been sent."

    if user and not user.is_verified:
        token = create_email_verification_token(email_clean)
        verify_url = str(request.url_for("verify_email_page")) + f"?token={token}"
        background_tasks.add_task(send_verification_email, email_clean, verify_url)

    return templates.TemplateResponse(
        request=request,
        name="auth/resend_verification.html",
        context={"message": success_msg}
    )
