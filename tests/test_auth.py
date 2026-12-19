import pytest

from app.security import TokenManager

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"


def test_register_login_and_me(client, auth_header):
    response = client.get(ME, headers=auth_header)
    assert response.status_code == 200
    assert response.get_json() == {"id": 1, "username": "alice"}


def test_duplicate_username_is_rejected_case_insensitively(client, auth_header):
    response = client.post(REGISTER, json={"username": "ALICE", "password": "s3cret-pass"})
    assert response.status_code == 409


@pytest.mark.parametrize("username", ["alice", "nobody"])
def test_wrong_credentials_look_identical(client, auth_header, username):
    response = client.post(LOGIN, json={"username": username, "password": "wrong-pass"})
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "invalid_credentials"


def test_validation_error_does_not_echo_the_password(client):
    response = client.post(REGISTER, json={"username": "bob", "password": "short1"})
    assert response.status_code == 400
    assert "short1" not in response.get_data(as_text=True)


@pytest.mark.parametrize("header", [None, "Bearer", "Bearer nonsense", "Token abc"])
def test_bad_authorization_header(client, header):
    headers = {"Authorization": header} if header else {}
    assert client.get(ME, headers=headers).status_code == 401


def test_expired_token_is_rejected(client, config):
    token = TokenManager(config.jwt_secret_key, -1, config.jwt_issuer).create(1, "alice")
    response = client.get(ME, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.get_json()["error"]["message"] == "token has expired"


def test_token_signed_with_another_key_is_rejected(client, config):
    token = TokenManager("x" * 32, 5, config.jwt_issuer).create(1, "alice")
    assert client.get(ME, headers={"Authorization": f"Bearer {token}"}).status_code == 401
