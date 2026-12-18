"""Tests run without a database.

Because services receive their repositories from outside, we can hand them
in-memory fakes. This is the practical payoff of the layered design.
"""
import pytest

from app import create_app
from app.config import Config
from app.container import Container
from app.errors import DuplicateBookError, UsernameTakenError
from app.models import Book, User
from app.security import TokenManager
from app.services.auth_service import AuthService
from app.services.book_service import BookService


class FakeBooks:
    def __init__(self):
        self.rows: dict[int, Book] = {}
        self.next_id = 1

    def _check_unique(self, book, ignore_id=None):
        for row in self.rows.values():
            if row.id != ignore_id and (row.book_name, row.author) == (book.book_name, book.author):
                raise DuplicateBookError()

    def list_page(self, limit, offset):
        return [self.rows[i] for i in sorted(self.rows)][offset : offset + limit]

    def get(self, book_id):
        return self.rows.get(book_id)

    def create(self, book):
        self._check_unique(book)
        created = Book(**vars(book), id=self.next_id)
        self.rows[created.id] = created
        self.next_id += 1
        return created

    def update(self, book_id, book):
        if book_id not in self.rows:
            return None
        self._check_unique(book, ignore_id=book_id)
        self.rows[book_id] = Book(**vars(book), id=book_id)
        return self.rows[book_id]

    def delete(self, book_id):
        return self.rows.pop(book_id, None) is not None


class FakeUsers:
    def __init__(self):
        self.rows: dict[str, User] = {}

    def find_by_username(self, username):
        return self.rows.get(username)

    def create(self, username, password_hash):
        if username in self.rows:
            raise UsernameTakenError()
        user = User(id=len(self.rows) + 1, username=username, password_hash=password_hash)
        self.rows[username] = user
        return user


@pytest.fixture
def config():
    return Config(database_url="postgresql://unused", jwt_secret_key="t" * 32)


@pytest.fixture
def client(config):
    tokens = TokenManager(config.jwt_secret_key, config.jwt_expires_minutes, config.jwt_issuer)
    container = Container(
        auth_service=AuthService(FakeUsers(), tokens),
        book_service=BookService(FakeBooks()),
        token_manager=tokens,
        is_database_ready=lambda: True,
    )
    return create_app(config, container).test_client()


@pytest.fixture
def auth_header(client):
    credentials = {"username": "alice", "password": "s3cret-pass"}
    client.post("/api/v1/auth/register", json=credentials)
    token = client.post("/api/v1/auth/login", json=credentials).get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
