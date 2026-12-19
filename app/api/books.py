"""Book endpoints. Reading is public; changing data needs a token."""
from flask import Blueprint, request

from app.api.helpers import container, json_body, jwt_required
from app.schemas.book import BookListResponse, BookRequest, BookResponse, PageQuery

books_bp = Blueprint("books", __name__)

# Largest value a BIGINT column can hold; anything bigger is simply a 404.
BOOK_ID = "<int(max=9223372036854775807):book_id>"


@books_bp.get("")
def list_books():
    page = PageQuery.model_validate(request.args.to_dict())
    books = container().book_service.list_books(page.limit, page.offset)
    return BookListResponse(
        items=[BookResponse.from_domain(b) for b in books],
        limit=page.limit,
        offset=page.offset,
    ).model_dump(mode="json")


@books_bp.get(f"/{BOOK_ID}")
def get_book(book_id: int):
    book = container().book_service.get_book(book_id)
    return BookResponse.from_domain(book).model_dump(mode="json")


@books_bp.post("")
@jwt_required
def create_book():
    dto = BookRequest.model_validate(json_body())
    book = container().book_service.create_book(dto.to_domain())
    return BookResponse.from_domain(book).model_dump(mode="json"), 201


@books_bp.put(f"/{BOOK_ID}")
@jwt_required
def update_book(book_id: int):
    dto = BookRequest.model_validate(json_body())
    book = container().book_service.update_book(book_id, dto.to_domain())
    return BookResponse.from_domain(book).model_dump(mode="json")


@books_bp.delete(f"/{BOOK_ID}")
@jwt_required
def delete_book(book_id: int):
    container().book_service.delete_book(book_id)
    return "", 204
