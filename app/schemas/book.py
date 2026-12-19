from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models import Book, NewBook


class BookRequest(BaseModel):
    """Body of POST and PUT."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    book_name: str = Field(min_length=1, max_length=200)
    # Decimal, not float: money must not pick up rounding errors.
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    author: str = Field(min_length=1, max_length=120)
    genre: str = Field(min_length=1, max_length=60)

    def to_domain(self) -> NewBook:
        return NewBook(**self.model_dump())


class BookResponse(BaseModel):
    id: int
    book_name: str
    price: float  # JSON number; storage and calculations stay Decimal
    author: str
    genre: str

    @classmethod
    def from_domain(cls, book: Book) -> "BookResponse":
        return cls.model_validate(book, from_attributes=True)


class PageQuery(BaseModel):
    """Query string of GET /books. An unbounded list will not scale."""

    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=1_000_000)


class BookListResponse(BaseModel):
    items: list[BookResponse]
    limit: int
    offset: int
