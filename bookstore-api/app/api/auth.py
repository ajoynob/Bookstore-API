from flask import Blueprint, g

from app.api.helpers import container, json_body, jwt_required
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/register")
def register():
    dto = RegisterRequest.model_validate(json_body())
    user = container().auth_service.register(dto.username, dto.password.get_secret_value())
    return UserResponse(id=user.id, username=user.username).model_dump(), 201


@auth_bp.post("/login")
def login():
    dto = LoginRequest.model_validate(json_body())
    token, expires_in = container().auth_service.login(
        dto.username, dto.password.get_secret_value()
    )
    return TokenResponse(access_token=token, expires_in=expires_in).model_dump()


@auth_bp.get("/me")
@jwt_required
def me():
    """Replaces the old /status endpoint."""
    return UserResponse(id=g.user_id, username=g.username).model_dump()
