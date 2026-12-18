"""Domain objects, passed between services and repositories.

They know nothing about HTTP, JSON or SQL.
"""
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class NewBook:
    book_name: str
    price: Decimal
    author: str
    genre: str


@dataclass(frozen=True)
class Book(NewBook):
    id: int


@dataclass(frozen=True)
class User:
    id: int
    username: str
    password_hash: str
