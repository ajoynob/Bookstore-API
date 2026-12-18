from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,  # "Alice" and "alice" are the same account
        min_length=3,
        max_length=50,
        pattern=r"^[A-Za-z0-9_.-]+$",
    ),
]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: Username
    # SecretStr hides the value in logs and tracebacks. Not stripped:
    # spaces are legal password characters.
    password: SecretStr = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: Username
    # No minimum-length rule here: login only checks what was registered.
    password: SecretStr = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    """Lists exactly what may leave the server. No password hash."""

    id: int
    username: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
