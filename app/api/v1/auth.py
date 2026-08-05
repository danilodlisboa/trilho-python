from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from app.api.v1.deps import get_current_user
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
from app.schemas.auth import (
    ForgotPasswordRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
    UserRegister,
    VerifyEmailRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(
    user_in: UserRegister,
    request: Request,
    background_tasks: BackgroundTasks
):
    """Registers a new user account and dispatches an email verification link."""
    email_clean = user_in.email.strip().lower()
    existing_user = await User.find_one(User.email == email_clean)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )

    hashed = hash_password(user_in.password)
    user = User(
        name=user_in.name.strip(),
        email=email_clean,
        password_hash=hashed,
        avatar_url=f"https://api.dicebear.com/7.x/avataaars/svg?seed={user_in.name.strip()}",
        is_verified=False
    )
    await user.insert()

    token = create_email_verification_token(email_clean)
    verify_url = str(request.url_for("verify_email_page")) + f"?token={token}"
    background_tasks.add_task(send_verification_email, email_clean, verify_url)

    return UserOut(
        id=str(user.id),
        name=user.name,
        email=user.email,
        avatar_url=user.avatar_url,
        is_verified=user.is_verified
    )

@router.post("/login", response_model=TokenResponse)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """OAuth2 password login flow returning a JWT Access Token."""
    user = await User.find_one(User.email == form_data.username.strip().lower())
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email address not verified. Please verify your email before logging in."
        )

    access_token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=access_token, token_type="bearer")

@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Retrieves the authenticated user profile."""
    return UserOut(
        id=str(current_user.id),
        name=current_user.name,
        email=current_user.email,
        avatar_url=current_user.avatar_url,
        is_verified=current_user.is_verified
    )


@router.post("/forgot-password")
async def api_forgot_password(
    req_in: ForgotPasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks
):
    """Triggers password reset flow and emails reset link."""
    email_clean = req_in.email.strip().lower()
    user = await User.find_one(User.email == email_clean)
    
    if user:
        token = create_password_reset_token(email_clean)
        reset_url = str(request.url_for("reset_password_page")) + f"?token={token}"
        background_tasks.add_task(send_password_reset_email, email_clean, reset_url)

    return {"message": "If an account exists with this email, a password reset link has been sent."}


@router.post("/reset-password")
async def api_reset_password(req_in: ResetPasswordRequest):
    """Resets user password using a valid reset JWT token."""
    email = decode_password_reset_token(req_in.token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token"
        )

    if len(req_in.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters long"
        )

    user = await User.find_one(User.email == email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found"
        )

    user.password_hash = hash_password(req_in.password)
    await user.save()

    return {"message": "Password updated successfully"}


@router.post("/verify-email")
async def api_verify_email(req_in: VerifyEmailRequest):
    """Verifies a user's email address using a valid verification JWT token."""
    email = decode_email_verification_token(req_in.token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired email verification token"
        )

    user = await User.find_one(User.email == email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found"
        )

    user.is_verified = True
    await user.save()

    return {"message": "Email verified successfully"}


@router.post("/resend-verification")
async def api_resend_verification(
    req_in: ResendVerificationRequest,
    request: Request,
    background_tasks: BackgroundTasks
):
    """Resends email verification link if user is not yet verified."""
    email_clean = req_in.email.strip().lower()
    user = await User.find_one(User.email == email_clean)

    if user and not user.is_verified:
        token = create_email_verification_token(email_clean)
        verify_url = str(request.url_for("verify_email_page")) + f"?token={token}"
        background_tasks.add_task(send_verification_email, email_clean, verify_url)

    return {"message": "If an account exists with this email address and is not yet verified, a new verification link has been sent."}
