"""PostgreSQL storage for users."""
from psycopg.errors import UniqueViolation
from psycopg_pool import ConnectionPool

from app.errors import UsernameTakenError
from app.models import User


class PostgresUserRepository:
    def __init__(self, pool: ConnectionPool):
        self._pool = pool

    def find_by_username(self, username: str) -> User | None:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT id, username, password_hash FROM users WHERE username = %s",
                (username,),
            ).fetchone()
        return User(**row) if row else None

    def create(self, username: str, password_hash: str) -> User:
        try:
            with self._pool.connection() as conn:
                row = conn.execute(
                    """
                    INSERT INTO users (username, password_hash)
                    VALUES (%s, %s)
                    RETURNING id, username, password_hash
                    """,
                    (username, password_hash),
                ).fetchone()
        except UniqueViolation as error:
            raise UsernameTakenError() from error
        return User(**row)
