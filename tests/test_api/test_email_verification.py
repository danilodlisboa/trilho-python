import pytest
from httpx import AsyncClient
from app.core.security import (
    create_email_verification_token,
    decode_email_verification_token,
    hash_password,
)
from app.models.user import User


@pytest.mark.asyncio
async def test_email_verification_token_generation_and_validation():
    """Verifies generating and decoding valid 24-hour email verification JWT tokens."""
    email = "verification_test@trilho.com"
    token = create_email_verification_token(email)

    decoded_email = decode_email_verification_token(token)
    assert decoded_email == email


@pytest.mark.asyncio
async def test_invalid_email_verification_tokens():
    """Verifies that invalid or non-verification tokens are rejected."""
    assert decode_email_verification_token("invalid.token.str") is None


@pytest.mark.asyncio
async def test_registration_requires_email_verification_flow(async_client: AsyncClient):
    """Full REST API test: register user, block login until email verified, verify email, and log in."""
    email = "new_api_user@trilho.com"
    password = "SecurePassword123"

    # Register user
    reg_res = await async_client.post("/api/v1/auth/register", json={
        "name": "New User",
        "email": email,
        "password": password
    })
    assert reg_res.status_code == 201
    assert reg_res.json()["is_verified"] is False

    # Login attempt before verification -> 403 Forbidden
    login_fail = await async_client.post("/api/v1/auth/login", data={
        "username": email,
        "password": password
    })
    assert login_fail.status_code == 403
    assert "Email address not verified" in login_fail.json()["detail"]

    # Verify Email via REST API
    token = create_email_verification_token(email)
    verify_res = await async_client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verify_res.status_code == 200
    assert verify_res.json()["message"] == "Email verified successfully"

    # Login attempt after verification -> 200 OK
    login_success = await async_client.post("/api/v1/auth/login", data={
        "username": email,
        "password": password
    })
    assert login_success.status_code == 200
    assert "access_token" in login_success.json()


@pytest.mark.asyncio
async def test_unverified_user_web_login_blocking_and_resend_flow(async_client: AsyncClient):
    """Full Web UI test: unverified login block, resend verification, and GET /verify-email activation."""
    email = "web_unverified@trilho.com"
    user = User(
        name="Unverified Web User",
        email=email,
        password_hash=hash_password("Password123"),
        is_verified=False
    )
    await user.insert()

    # Attempt Web Login
    login_res = await async_client.post("/login", data={
        "email": email,
        "password": "Password123"
    })
    assert login_res.status_code == 403
    assert "Your email address is not verified yet" in login_res.text
    assert "Resend Verification Email" in login_res.text

    # Resend Verification Link
    resend_res = await async_client.post("/resend-verification", data={"email": email})
    assert resend_res.status_code == 200
    assert "Check Your Inbox" in resend_res.text

    # GET /verify-email with valid token
    token = create_email_verification_token(email)
    verify_res = await async_client.get(f"/verify-email?token={token}")
    assert verify_res.status_code == 303
    assert "Email+verified+successfully" in verify_res.headers["location"]

    # Verify user record updated in database
    updated_user = await User.find_one(User.email == email)
    assert updated_user.is_verified is True
