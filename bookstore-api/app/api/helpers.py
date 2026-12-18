"""Small shared helpers for the route modules."""
from functools import wraps

from flask import current_app, g, request

from app.container import Container
from app.errors import UnauthorizedError


def container() -> Container:
    return current_app.extensions["container"]


def json_body():
    # Missing or broken JSON becomes None, which the DTO rejects with a 400.
    return request.get_json(silent=True)


def jwt_required(view):
    """Allow the request only with a valid `Authorization: Bearer <token>` header."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            raise UnauthorizedError("missing bearer token")

        claims = container().token_manager.decode(token.strip())
        g.user_id = int(claims["sub"])
        g.username = claims["username"]
        return view(*args, **kwargs)

    return wrapper
