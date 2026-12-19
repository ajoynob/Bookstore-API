"""Probes for Docker, Kubernetes or a load balancer."""
from flask import Blueprint

from app.api.helpers import container

health_bp = Blueprint("health", __name__)


@health_bp.get("/live")
def live():
    """Is the process running?"""
    return {"status": "ok"}


@health_bp.get("/ready")
def ready():
    """Can it serve traffic, i.e. is the database reachable?"""
    if not container().is_database_ready():
        return {"status": "database unavailable"}, 503
    return {"status": "ok"}
