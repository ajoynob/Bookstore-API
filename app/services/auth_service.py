from app.errors import InvalidCredentialsError
from app.models import User
from app.repositories.base import UserRepository
from app.security import TokenManager, hash_password, verify_password


class AuthService:
    def __init__(self, users: UserRepository, tokens: TokenManager):
        self._users = users
        self._tokens = tokens

    def register(self, username: str, password: str) -> User:
        # No "does it exist?" check first: two requests could both pass it.
        # The database UNIQUE constraint decides, and the repository reports it.
        return self._users.create(username, hash_password(password))

    def login(self, username: str, password: str) -> tuple[str, int]:
        user = self._users.find_by_username(username)
        if not verify_password(user.password_hash if user else None, password):
            raise InvalidCredentialsError()  # same answer for either mistake
        return self._tokens.create(user.id, user.username), self._tokens.expires_in_seconds
