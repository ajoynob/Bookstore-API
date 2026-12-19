"""PostgreSQL storage for books.

Values are always passed as parameters (%s), never formatted into the SQL
string. That is what prevents SQL injection.
"""
from dataclasses import asdict

from psycopg.errors import UniqueViolation
from psycopg_pool import ConnectionPool

from app.errors import DuplicateBookError
from app.models import Book, NewBook

COLUMNS = "id, book_name, price, author, genre"


class PostgresBookRepository:
    def __init__(self, pool: ConnectionPool):
        self._pool = pool

    def list_page(self, limit: int, offset: int) -> list[Book]:
        # pool.connection() commits on success, rolls back on error,
        # and returns the connection to the pool.
        with self._pool.connection() as conn:
            rows = conn.execute(
                f"SELECT {COLUMNS} FROM books ORDER BY id LIMIT %s OFFSET %s",
                (limit, offset),
            ).fetchall()
        return [Book(**row) for row in rows]

    def get(self, book_id: int) -> Book | None:
        with self._pool.connection() as conn:
            row = conn.execute(
                f"SELECT {COLUMNS} FROM books WHERE id = %s", (book_id,)
            ).fetchone()
        return Book(**row) if row else None

    def create(self, book: NewBook) -> Book:
        try:
            with self._pool.connection() as conn:
                row = conn.execute(
                    f"""
                    INSERT INTO books (book_name, price, author, genre)
                    VALUES (%(book_name)s, %(price)s, %(author)s, %(genre)s)
                    RETURNING {COLUMNS}
                    """,
                    asdict(book),
                ).fetchone()
        except UniqueViolation as error:
            raise DuplicateBookError() from error
        return Book(**row)

    def update(self, book_id: int, book: NewBook) -> Book | None:
        try:
            with self._pool.connection() as conn:
                row = conn.execute(
                    f"""
                    UPDATE books
                    SET book_name = %(book_name)s, price = %(price)s,
                        author = %(author)s, genre = %(genre)s, updated_at = now()
                    WHERE id = %(id)s
                    RETURNING {COLUMNS}
                    """,
                    {**asdict(book), "id": book_id},
                ).fetchone()
        except UniqueViolation as error:
            raise DuplicateBookError() from error
        return Book(**row) if row else None

    def delete(self, book_id: int) -> bool:
        with self._pool.connection() as conn:
            cursor = conn.execute("DELETE FROM books WHERE id = %s", (book_id,))
            return cursor.rowcount > 0
