from typing import Callable, Optional
from fastapi import BackgroundTasks, HTTPException, status
from app.core.email import send_password_reset_email, send_verification_email
from app.core.security import (
    create_email_verification_token,
    create_password_reset_token,
    decode_email_verification_token,
    decode_password_reset_token,
    hash_password,
    verify_password,
)
from app.models.user import User


async def register_user(
    name: str,
    email: str,
    password: str,
    background_tasks: BackgroundTasks,
    verify_url_builder: Callable[[str], str]
) -> User:
    """Registers a new user, hashes password, and dispatches activation email via BackgroundTasks."""
    email_clean = email.strip().lower()
    existing_user = await User.find_one(User.email == email_clean)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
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
    verify_url = verify_url_builder(token)
    background_tasks.add_task(send_verification_email, email_clean, verify_url)

    return user


async def authenticate_user(email: str, password: str) -> User:
    """Authenticates user credentials and verifies account activation state."""
    user = await User.find_one(User.email == email.strip().lower())
    if not user or not verify_password(password, user.password_hash):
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

    return user


async def verify_email_account(token: str) -> User:
    """Decodes email verification JWT token and marks account as verified."""
    email = decode_email_verification_token(token)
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
    return user


async def resend_verification_email(
    email: str,
    background_tasks: BackgroundTasks,
    verify_url_builder: Callable[[str], str]
) -> bool:
    """Resends email verification link if user exists and is not yet verified."""
    email_clean = email.strip().lower()
    user = await User.find_one(User.email == email_clean)

    if user and not user.is_verified:
        token = create_email_verification_token(email_clean)
        verify_url = verify_url_builder(token)
        background_tasks.add_task(send_verification_email, email_clean, verify_url)

    return True


async def forgot_password_request(
    email: str,
    background_tasks: BackgroundTasks,
    reset_url_builder: Callable[[str], str]
) -> bool:
    """Triggers password reset flow and emails reset link."""
    email_clean = email.strip().lower()
    user = await User.find_one(User.email == email_clean)

    if user:
        token = create_password_reset_token(email_clean)
        reset_url = reset_url_builder(token)
        background_tasks.add_task(send_password_reset_email, email_clean, reset_url)

    return True


async def reset_password_with_token(token: str, new_password: str) -> User:
    """Resets user password using a valid reset JWT token."""
    email = decode_password_reset_token(token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token"
        )

    if len(new_password) < 6:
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

    user.password_hash = hash_password(new_password)
    await user.save()
    return user
