"""Configuration, read once from environment variables.

Secrets and per-environment values never live in code. In local development
they come from a `.env` file; in production the platform injects them.
"""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

MIN_SECRET_LENGTH = 32


@dataclass(frozen=True)
class Config:
    database_url: str
    jwt_secret_key: str
    jwt_expires_minutes: int = 30
    jwt_issuer: str = "bookstore-api"
    db_pool_min_size: int = 1
    db_pool_max_size: int = 5
    log_level: str = "INFO"
    max_content_length: int = 64 * 1024  # reject request bodies over 64 KB

    def __post_init__(self) -> None:
        # Fail at startup, not on the first request.
        if not self.database_url:
            raise RuntimeError("DATABASE_URL is required")
        if len(self.jwt_secret_key) < MIN_SECRET_LENGTH:
            raise RuntimeError(
                f"JWT_SECRET_KEY must be at least {MIN_SECRET_LENGTH} characters"
            )

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv()  # real environment variables win over .env
        return cls(
            database_url=os.getenv("DATABASE_URL", ""),
            jwt_secret_key=os.getenv("JWT_SECRET_KEY", ""),
            jwt_expires_minutes=int(os.getenv("JWT_EXPIRES_MINUTES", "30")),
            jwt_issuer=os.getenv("JWT_ISSUER", "bookstore-api"),
            db_pool_min_size=int(os.getenv("DB_POOL_MIN_SIZE", "1")),
            db_pool_max_size=int(os.getenv("DB_POOL_MAX_SIZE", "5")),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )
