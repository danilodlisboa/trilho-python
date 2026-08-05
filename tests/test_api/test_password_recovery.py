import pytest
from httpx import AsyncClient
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    decode_password_reset_token,
    hash_password,
    verify_password,
)
from app.models.user import User


@pytest.mark.asyncio
async def test_password_reset_token_generation_and_validation():
    """Verifies generating and decoding valid password reset JWT tokens."""
    email = "test_reset@trilho.com"
    token = create_password_reset_token(email)
    
    decoded_email = decode_password_reset_token(token)
    assert decoded_email == email


@pytest.mark.asyncio
async def test_expired_or_invalid_password_reset_token():
    """Verifies that invalid tokens or regular access tokens are rejected by decode_password_reset_token."""
    # Invalid token string
    assert decode_password_reset_token("invalid.token.str") is None

    # Regular access token (not type: password_reset)
    access_token = create_access_token("user_123")
    assert decode_password_reset_token(access_token) is None


@pytest.mark.asyncio
async def test_forgot_and_reset_password_api_flow(async_client: AsyncClient):
    """Full REST API integration test: request reset link, reset password, and log in with new password."""
    email = "api_recovery@trilho.com"
    old_pass = "OldSecret123"
    new_pass = "NewSecret456"

    # Register user
    reg_res = await async_client.post("/api/v1/auth/register", json={
        "name": "Recovery User",
        "email": email,
        "password": old_pass
    })
    assert reg_res.status_code == 201

    # Trigger forgot password
    forgot_res = await async_client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert forgot_res.status_code == 200
    assert "password reset link has been sent" in forgot_res.json()["message"]

    # Generate token directly to simulate link received in email
    reset_token = create_password_reset_token(email)

    # Perform password reset
    reset_res = await async_client.post("/api/v1/auth/reset-password", json={
        "token": reset_token,
        "password": new_pass
    })
    assert reset_res.status_code == 200
    assert reset_res.json()["message"] == "Password updated successfully"

    # Verify old password fails
    fail_login = await async_client.post("/api/v1/auth/login", data={
        "username": email,
        "password": old_pass
    })
    assert fail_login.status_code == 401

    # Verify new password succeeds
    success_login = await async_client.post("/api/v1/auth/login", data={
        "username": email,
        "password": new_pass
    })
    assert success_login.status_code == 200
    assert "access_token" in success_login.json()


@pytest.mark.asyncio
async def test_forgot_password_web_flow(async_client: AsyncClient):
    """Full Web UI integration test: render pages and execute form submissions."""
    email = "web_recovery@trilho.com"
    user = User(
        name="Web User",
        email=email,
        password_hash=hash_password("OldPassword123")
    )
    await user.insert()

    # GET /forgot-password
    get_forgot = await async_client.get("/forgot-password")
    assert get_forgot.status_code == 200
    assert "Reset Password" in get_forgot.text

    # POST /forgot-password
    post_forgot = await async_client.get(f"/forgot-password?email={email}")
    assert post_forgot.status_code == 200

    # GET /reset-password with valid token
    token = create_password_reset_token(email)
    get_reset = await async_client.get(f"/reset-password?token={token}")
    assert get_reset.status_code == 200
    assert "Set New Password" in get_reset.text

    # POST /reset-password
    post_reset = await async_client.post("/reset-password", data={
        "token": token,
        "password": "BrandNewPassword789",
        "confirm_password": "BrandNewPassword789"
    })
    assert post_reset.status_code == 303
    assert post_reset.headers["location"] == "/login?message=Password+updated+successfully!+Please+log+in."

    # Verify user record updated in DB
    updated_user = await User.find_one(User.email == email)
    assert verify_password("BrandNewPassword789", updated_user.password_hash) is True
