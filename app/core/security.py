from datetime import datetime, timedelta, timezone
from typing import Any, Optional
import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher
from app.core.config import settings

# Modern password hasher using pwdlib bcrypt hasher
password_hash = PasswordHash((BcryptHasher(),))

def hash_password(password: str) -> str:
    """Hashes a plain text password."""
    return password_hash.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain text password against a hash."""
    try:
        return password_hash.verify(plain_password, hashed_password)
    except Exception:
        return False

def create_access_token(subject: str | Any, expires_delta: Optional[timedelta] = None) -> str:
    """Generates a signed JWT access token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "iat": datetime.now(timezone.utc)
    }
    encoded_jwt = jwt.encode(to_encode, settings.get_secret_key(), algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict[str, Any]]:
    """Decodes and validates a JWT access token."""
    try:
        payload = jwt.decode(token, settings.get_secret_key(), algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None


def create_password_reset_token(email: str, expires_delta: Optional[timedelta] = None) -> str:
    """Generates a short-lived signed JWT password reset token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.RESET_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "exp": expire,
        "sub": email.lower().strip(),
        "type": "password_reset",
        "iat": datetime.now(timezone.utc)
    }
    return jwt.encode(to_encode, settings.get_secret_key(), algorithm=settings.JWT_ALGORITHM)


def decode_password_reset_token(token: str) -> Optional[str]:
    """Decodes and validates a password reset JWT token, returning the target email if valid."""
    try:
        payload = jwt.decode(token, settings.get_secret_key(), algorithms=[settings.JWT_ALGORITHM])
        if payload.get("type") != "password_reset":
            return None
        return payload.get("sub")
    except jwt.PyJWTError:
        return None


def create_email_verification_token(email: str, expires_delta: Optional[timedelta] = None) -> str:
    """Generates a signed 24-hour JWT email verification token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(hours=24)

    to_encode = {
        "exp": expire,
        "sub": email.lower().strip(),
        "type": "email_verification",
        "iat": datetime.now(timezone.utc)
    }
    return jwt.encode(to_encode, settings.get_secret_key(), algorithm=settings.JWT_ALGORITHM)


def decode_email_verification_token(token: str) -> Optional[str]:
    """Decodes and validates an email verification JWT token, returning the target email if valid."""
    try:
        payload = jwt.decode(token, settings.get_secret_key(), algorithms=[settings.JWT_ALGORITHM])
        if payload.get("type") != "email_verification":
            return None
        return payload.get("sub")
    except jwt.PyJWTError:
        return None
