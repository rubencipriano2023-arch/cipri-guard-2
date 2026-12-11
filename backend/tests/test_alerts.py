from fastapi.testclient import TestClient


def _asset(client: TestClient, headers: dict[str, str]) -> str:
    r = client.post("/api/v1/assets", json={"name": "Robô AGV", "kind": "robot"}, headers=headers)
    return r.json()["id"]


def test_create_alert_linked_to_asset(client: TestClient, auth) -> None:
    asset_id = _asset(client, auth)
    r = client.post(
        "/api/v1/alerts",
        json={"title": "GPS incoerente", "severity": "high", "asset_id": asset_id},
        headers=auth,
    )
    assert r.status_code == 201
    alert = r.json()
    assert alert["status"] == "open"
    assert alert["source"] == "manual"
    assert alert["asset_id"] == asset_id


def test_alert_status_lifecycle(client: TestClient, auth) -> None:
    alert = client.post(
        "/api/v1/alerts", json={"title": "Teste", "severity": "low"}, headers=auth
    ).json()
    url = f"/api/v1/alerts/{alert['id']}/status"

    r = client.patch(url, json={"status": "resolved"}, headers=auth)
    assert r.json()["status"] == "resolved"
    assert r.json()["resolved_at"] is not None

    r = client.patch(url, json={"status": "open"}, headers=auth)
    assert r.json()["resolved_at"] is None


def test_filter_alerts_by_status(client: TestClient, auth) -> None:
    a = client.post("/api/v1/alerts", json={"title": "A", "severity": "low"}, headers=auth).json()
    client.post("/api/v1/alerts", json={"title": "B", "severity": "critical"}, headers=auth)
    client.patch(f"/api/v1/alerts/{a['id']}/status", json={"status": "resolved"}, headers=auth)

    r = client.get("/api/v1/alerts", params={"status": "open"}, headers=auth)
    assert [x["title"] for x in r.json()] == ["B"]


def test_cannot_link_alert_to_other_org_asset(client: TestClient, make_user) -> None:
    a = make_user(email="a@a.pt", org="Empresa A")
    b = make_user(email="b@b.pt", org="Empresa B")
    asset_of_a = _asset(client, a)
    r = client.post(
        "/api/v1/alerts",
        json={"title": "Truque", "severity": "low", "asset_id": asset_of_a},
        headers=b,
    )
    assert r.status_code == 404


def test_dashboard_summary(client: TestClient, auth) -> None:
    _asset(client, auth)
    client.post("/api/v1/alerts", json={"title": "A", "severity": "high"}, headers=auth)
    client.post("/api/v1/alerts", json={"title": "B", "severity": "high"}, headers=auth)

    r = client.get("/api/v1/dashboard/summary", headers=auth)
    assert r.json() == {
        "total_assets": 1,
        "assets_by_kind": {"robot": 1},
        "open_alerts": 2,
        "open_alerts_by_severity": {"high": 2},
    }
