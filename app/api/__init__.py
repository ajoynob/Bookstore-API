"""HTTP layer: read the request, validate it, call a service, shape the response.

No business rules and no SQL here.
"""
from flask import Flask

from app.api.auth import auth_bp
from app.api.books import books_bp
from app.api.health import health_bp

API_PREFIX = "/api/v1"

#Blueprints help to create route groups
def register_blueprints(app: Flask) -> None:
    app.register_blueprint(health_bp, url_prefix="/health")
    app.register_blueprint(auth_bp, url_prefix=f"{API_PREFIX}/auth")
    app.register_blueprint(books_bp, url_prefix=f"{API_PREFIX}/books")
