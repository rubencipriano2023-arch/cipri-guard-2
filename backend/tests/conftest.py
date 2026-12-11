"""Configuração partilhada pelos testes.

Cada teste corre com uma base de dados SQLite nova, em memória, por isso os
testes não dependem uns dos outros nem de um PostgreSQL a correr.
"""

from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app

PASSWORD = "palavra-passe-segura-123"


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Iterator[Session]:
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    engine.dispose()


@pytest.fixture
def make_user(client: TestClient) -> Callable[..., dict[str, str]]:
    """Regista uma organização nova e devolve os cabeçalhos de autenticação do owner."""

    def _make(email: str = "ruben@example.com", org: str = "Empresa A") -> dict[str, str]:
        r = client.post(
            "/api/v1/auth/register",
            json={
                "organization_name": org,
                "full_name": "Rúben Teste",
                "email": email,
                "password": PASSWORD,
            },
        )
        assert r.status_code == 201, r.text
        r = client.post("/api/v1/auth/login", data={"username": email, "password": PASSWORD})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return _make


@pytest.fixture
def auth(make_user: Callable[..., dict[str, str]]) -> dict[str, str]:
    return make_user()
