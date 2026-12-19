"""Password hashing and JWT handling."""
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from werkzeug.security import check_password_hash, generate_password_hash

from app.errors import UnauthorizedError

ALGORITHM = "HS256"

# Used when a username does not exist, so that "unknown user" and "wrong
# password" take about the same time and cannot be told apart.
_DUMMY_HASH = generate_password_hash("dummy-password-for-timing")


def hash_password(password: str) -> str:
    """Salted, deliberately slow hash. The plain password is never stored."""
    return generate_password_hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    matches = check_password_hash(password_hash or _DUMMY_HASH, password)
    return matches and password_hash is not None


class TokenManager:
    """Creates and verifies signed, expiring access tokens."""

    def __init__(self, secret_key: str, expires_minutes: int, issuer: str):
        self._secret_key = secret_key
        self._issuer = issuer
        self.expires_in_seconds = expires_minutes * 60

    def create(self, user_id: int, username: str) -> str:
        now = datetime.now(timezone.utc)
        claims = {
            "sub": str(user_id),
            "username": username,
            "iss": self._issuer,
            "iat": now,
            "exp": now + timedelta(seconds=self.expires_in_seconds),
            "jti": uuid.uuid4().hex,
        }
        # A JWT is signed, not encrypted: anyone can read these claims.
        return jwt.encode(claims, self._secret_key, algorithm=ALGORITHM)

    def decode(self, token: str) -> dict:
        try:
            return jwt.decode(
                token,
                self._secret_key,
                algorithms=[ALGORITHM],  # fixed list: never trust the token header
                issuer=self._issuer,
                options={"require": ["sub", "exp", "iat", "iss"]},
            )
        except jwt.ExpiredSignatureError:
            raise UnauthorizedError("token has expired")
        except jwt.InvalidTokenError:
            raise UnauthorizedError("invalid token")
