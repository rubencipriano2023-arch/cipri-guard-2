import uuid

from fastapi.testclient import TestClient

DRONE = {"name": "Drone de inspeção X1", "kind": "drone", "version": "2.3", "criticality": "high"}


def test_create_and_get_asset(client: TestClient, auth) -> None:
    r = client.post("/api/v1/assets", json=DRONE, headers=auth)
    assert r.status_code == 201
    asset = r.json()
    assert asset["kind"] == "drone"

    r = client.get(f"/api/v1/assets/{asset['id']}", headers=auth)
    assert r.status_code == 200
    assert r.json()["name"] == DRONE["name"]


def test_list_filters_and_search(client: TestClient, auth) -> None:
    client.post("/api/v1/assets", json=DRONE, headers=auth)
    client.post(
        "/api/v1/assets", json={"name": "Router industrial", "kind": "product"}, headers=auth
    )

    r = client.get("/api/v1/assets", headers=auth)
    assert len(r.json()) == 2
    assert r.headers["X-Total-Count"] == "2"

    r = client.get("/api/v1/assets", params={"kind": "product"}, headers=auth)
    assert [a["name"] for a in r.json()] == ["Router industrial"]

    r = client.get("/api/v1/assets", params={"q": "INSPEÇÃO"}, headers=auth)
    assert len(r.json()) == 1


def test_update_asset_partial(client: TestClient, auth) -> None:
    asset = client.post("/api/v1/assets", json=DRONE, headers=auth).json()
    r = client.patch(f"/api/v1/assets/{asset['id']}", json={"version": "2.4"}, headers=auth)
    assert r.status_code == 200
    assert r.json()["version"] == "2.4"
    assert r.json()["criticality"] == "high"  # o resto fica igual


def test_delete_asset(client: TestClient, auth) -> None:
    asset = client.post("/api/v1/assets", json=DRONE, headers=auth).json()
    assert client.delete(f"/api/v1/assets/{asset['id']}", headers=auth).status_code == 204
    assert client.get(f"/api/v1/assets/{asset['id']}", headers=auth).status_code == 404


def test_unknown_asset_is_404(client: TestClient, auth) -> None:
    assert client.get(f"/api/v1/assets/{uuid.uuid4()}", headers=auth).status_code == 404


def test_invalid_kind_rejected(client: TestClient, auth) -> None:
    r = client.post("/api/v1/assets", json={"name": "X", "kind": "submarino"}, headers=auth)
    assert r.status_code == 422


def test_organizations_are_isolated(client: TestClient, make_user) -> None:
    """Teste de segurança: a empresa B não vê nem mexe nos ativos da empresa A."""
    a = make_user(email="a@empresa-a.pt", org="Empresa A")
    b = make_user(email="b@empresa-b.pt", org="Empresa B")
    asset = client.post("/api/v1/assets", json=DRONE, headers=a).json()

    assert client.get("/api/v1/assets", headers=b).json() == []
    assert client.get(f"/api/v1/assets/{asset['id']}", headers=b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/assets/{asset['id']}", json={"name": "roubado"}, headers=b
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/assets/{asset['id']}", headers=b).status_code == 404
    # e o ativo continua intacto para a empresa A
    assert client.get(f"/api/v1/assets/{asset['id']}", headers=a).json()["name"] == DRONE["name"]
