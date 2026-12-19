"""One error format for the whole API.

Services raise domain errors (no Flask, no SQL in them). The handlers below
translate them to HTTP, so routes need no try/except blocks.

    {"error": {"code": "book_not_found", "message": "book not found"}}
"""
from flask import Flask
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException


class AppError(Exception):
    status_code = 500
    code = "internal_error"
    message = "something went wrong"

    def __init__(self, message: str | None = None):
        super().__init__(message or self.message)
        self.message = message or self.message


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"
    message = "authentication required"


class InvalidCredentialsError(UnauthorizedError):
    code = "invalid_credentials"
    message = "wrong username or password"


class BookNotFoundError(AppError):
    status_code = 404
    code = "book_not_found"
    message = "book not found"


class DuplicateBookError(AppError):
    status_code = 409
    code = "book_already_exists"
    message = "this author already has a book with that name"


class UsernameTakenError(AppError):
    status_code = 409
    code = "username_taken"
    message = "username already taken"


def _body(code: str, message: str, details: list | None = None) -> dict:
    error: dict = {"code": code, "message": message}
    if details:
        error["details"] = details
    return {"error": error}


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(error: AppError):
        headers = {"WWW-Authenticate": "Bearer"} if error.status_code == 401 else {}
        return _body(error.code, error.message), error.status_code, headers

    @app.errorhandler(ValidationError)
    def handle_validation_error(error: ValidationError):
        # Report which field failed and why. Never echo the input back:
        # it may contain a password.
        details = [
            {"field": ".".join(str(p) for p in e["loc"]) or "body", "message": e["msg"]}
            for e in error.errors(include_url=False, include_input=False, include_context=False)
        ]
        return _body("validation_failed", "request validation failed", details), 400

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        code = error.name.lower().replace(" ", "_")
        # Keep headers such as `Allow` on a 405 response.
        headers = [h for h in error.get_headers() if h[0].lower() != "content-type"]
        return _body(code, error.description), error.code, headers

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        # Full traceback goes to the log; the client learns nothing internal.
        app.logger.exception("unhandled error")
        return _body(AppError.code, AppError.message), 500
