"""Dependency wiring.

Each service receives its repository through the constructor instead of
creating it. Swapping PostgreSQL for CSV, or for a fake in tests, changes
only this wiring.
"""
from dataclasses import dataclass
from typing import Callable

from app.config import Config
from app.db.pool import create_pool, ping
from app.repositories.book_repository import PostgresBookRepository
from app.repositories.user_repository import PostgresUserRepository
from app.security import TokenManager
from app.services.auth_service import AuthService
from app.services.book_service import BookService


@dataclass
class Container:
    auth_service: AuthService
    book_service: BookService
    token_manager: TokenManager
    is_database_ready: Callable[[], bool]


def build_container(config: Config) -> Container:
    pool = create_pool(config)
    tokens = TokenManager(config.jwt_secret_key, config.jwt_expires_minutes, config.jwt_issuer)

    return Container(
        auth_service=AuthService(PostgresUserRepository(pool), tokens),
        book_service=BookService(PostgresBookRepository(pool)),
        token_manager=tokens,
        is_database_ready=lambda: ping(pool),
    )
