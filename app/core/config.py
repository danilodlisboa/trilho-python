import os
import secrets
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "Trilho"
    SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    RESET_TOKEN_EXPIRE_MINUTES: int = 15  # 15 minutes for password reset

    # External MongoDB Atlas Connection Settings
    MONGODB_URL: str = "mongodb+srv://username:password@cluster.mongodb.net/?retryWrites=true&w=majority"
    DATABASE_NAME: str = "trilho_db"

    # Email Service Settings (Resend API / SMTP)
    RESEND_API_KEY: str = ""
    SMTP_SERVER: str = "smtp.resend.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "onboarding@resend.dev"
    SMTP_FROM_NAME: str = "Trilho App"

    ENVIRONMENT: str = "development"
    ENABLE_SEED_ENDPOINT: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    def get_secret_key(self) -> str:
        """Returns SECRET_KEY, generating a random ephemeral key for development if not set."""
        if self.SECRET_KEY:
            return self.SECRET_KEY
        if self.ENVIRONMENT.lower() == "production":
            raise RuntimeError(
                "FATAL: SECRET_KEY must be explicitly set in production. "
                "Set SECRET_KEY environment variable or add it to .env file."
            )
        # Development: generate ephemeral key (changes on restart)
        return secrets.token_urlsafe(32)

settings = Settings()

# Validate SECRET_KEY is set in production at import time
if settings.ENVIRONMENT.lower() == "production" and not settings.SECRET_KEY:
    raise RuntimeError(
        "FATAL: SECRET_KEY must be explicitly set in production. "
        "Set SECRET_KEY environment variable or add it to .env file."
    )
