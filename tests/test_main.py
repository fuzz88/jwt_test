import pytest
from fastapi.testclient import TestClient
from app.main import app
from typing import TypedDict, Tuple
from fastapi import status

class UserDB(TypedDict):
    # username: password
    ...

client = TestClient(app)

def url_for(name: str, **path_params) -> str:
    return str(app.url_path_for(name, **path_params))

def get_jwt_token(username: str, password: str) -> str:
    resp = client.post(url_for("login"), data={"username": username, "password": password})
    assert resp.status_code == status.HTTP_200_OK
    return resp.json()["access_token"]

def test_index_authorized(valid_user: Tuple[str, str]) -> None:
    username, password = valid_user
    token = get_jwt_token(username, password)
    response = client.get(url_for("index"), headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == status.HTTP_200_OK
    assert "Hello, " in response.text and username in response.text

def test_index_unauthorized_no_credentials() -> None:
    response = client.get(url_for("index"))
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"] == "Not authenticated"

def test_index_unauthorized_wrong_credentials() -> None:
    token = get_jwt_token("admin", "wrongpassword") if False else None
    # Should fail to get token, so test direct call with bad token
    response = client.get(url_for("index"), headers={"Authorization": "Bearer badtoken"})
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"] == "Could not validate credentials"
