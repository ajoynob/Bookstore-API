"""Application factory.

This is the only place where the layers are wired together:

    routes  ->  services  ->  repositories  ->  PostgreSQL
"""
from flask import Flask

from app.api import register_blueprints
from app.config import Config
from app.container import Container, build_container
from app.errors import register_error_handlers
from app.logging_setup import register_request_logging


def create_app(config: Config | None = None, container: Container | None = None) -> Flask:
    """Build a configured Flask app.

    Both arguments are optional. Tests pass their own config and an in-memory
    container, so they can run without a database.
    """
    config = config or Config.from_env()

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = config.max_content_length
    app.extensions["app_config"] = config
    app.extensions["container"] = container or build_container(config)

    register_request_logging(app, config.log_level)
    register_error_handlers(app)
    register_blueprints(app)
    return app
