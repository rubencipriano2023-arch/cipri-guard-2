import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from tests.conftest import PASSWORD


def test_register_creates_owner(client: TestClient) -> None:
    r = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Drones do Norte",
            "full_name": "Rúben",
            "email": "Ruben@Example.com",
            "password": PASSWORD,
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "ruben@example.com"  # guardado em minúsculas
    assert body["role"] == "owner"
    assert "hashed_password" not in body  # nunca expor o hash


def test_register_rejects_duplicate_email(client: TestClient, make_user) -> None:
    make_user(email="a@example.com")
    r = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Outra",
            "full_name": "Outro",
            "email": "A@example.com",
            "password": PASSWORD,
        },
    )
    assert r.status_code == 409


def test_register_rejects_short_password(client: TestClient) -> None:
    r = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "X Lda",
            "full_name": "X",
            "email": "x@example.com",
            "password": "curta",
        },
    )
    assert r.status_code == 422


def test_login_wrong_password(client: TestClient, make_user) -> None:
    make_user(email="b@example.com")
    r = client.post(
        "/api/v1/auth/login", data={"username": "b@example.com", "password": "errada!!!!"}
    )
    assert r.status_code == 401


def test_login_unknown_email_same_error(client: TestClient) -> None:
    r = client.post("/api/v1/auth/login", data={"username": "ninguem@example.com", "password": "x"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Email ou palavra-passe incorretos."


def test_me_requires_token(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_rejects_tampered_token(client: TestClient, auth) -> None:
    token = auth["Authorization"] + "x"
    assert client.get("/api/v1/auth/me", headers={"Authorization": token}).status_code == 401


def test_me_returns_current_user(client: TestClient, auth) -> None:
    r = client.get("/api/v1/auth/me", headers=auth)
    assert r.status_code == 200
    assert r.json()["email"] == "ruben@example.com"


def test_production_refuses_dev_secret() -> None:
    with pytest.raises(ValueError):
        Settings(environment="production")
