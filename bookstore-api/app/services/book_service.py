from dataclasses import replace

from app.errors import BookNotFoundError
from app.models import Book, NewBook
from app.repositories.base import BookRepository


class BookService:
    def __init__(self, books: BookRepository):
        self._books = books

    def list_books(self, limit: int, offset: int) -> list[Book]:
        return self._books.list_page(limit, offset)

    def get_book(self, book_id: int) -> Book:
        book = self._books.get(book_id)
        if book is None:
            raise BookNotFoundError()
        return book

    def create_book(self, book: NewBook) -> Book:
        return self._books.create(self._normalise(book))

    def update_book(self, book_id: int, book: NewBook) -> Book:
        updated = self._books.update(book_id, self._normalise(book))
        if updated is None:
            raise BookNotFoundError()
        return updated

    def delete_book(self, book_id: int) -> None:
        if not self._books.delete(book_id):
            raise BookNotFoundError()

    @staticmethod
    def _normalise(book: NewBook) -> NewBook:
        """Business rule: titles and author names are stored in Title Case."""
        return replace(book, book_name=book.book_name.title(), author=book.author.title())
