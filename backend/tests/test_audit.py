from fastapi.testclient import TestClient


def test_actions_are_audited(client: TestClient, auth) -> None:
    asset = client.post(
        "/api/v1/assets", json={"name": "Sensor", "kind": "device"}, headers=auth
    ).json()
    client.patch(f"/api/v1/assets/{asset['id']}", json={"version": "1.1"}, headers=auth)
    client.delete(f"/api/v1/assets/{asset['id']}", headers=auth)

    r = client.get("/api/v1/audit", headers=auth)
    assert r.status_code == 200
    actions = [e["action"] for e in r.json()]
    for expected in ("organization.created", "asset.created", "asset.updated", "asset.deleted"):
        assert expected in actions


def test_audit_is_scoped_to_organization(client: TestClient, make_user) -> None:
    a = make_user(email="a@a.pt", org="Empresa A")
    b = make_user(email="b@b.pt", org="Empresa B")
    client.post("/api/v1/assets", json={"name": "Só da A", "kind": "device"}, headers=a)

    actions_b = [e["action"] for e in client.get("/api/v1/audit", headers=b).json()]
    assert "asset.created" not in actions_b
