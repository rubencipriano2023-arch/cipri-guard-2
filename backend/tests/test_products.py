"""Testes do módulo Produtos (CRA): SBOM, vulnerabilidades e rascunho CRA."""

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.services.sbom import SbomError, parse_cyclonedx
from app.services.vulndata import DemoSources, LiveSources, get_vuln_sources

SAMPLE = Path(__file__).resolve().parents[2] / "samples" / "gateway-iot-sbom.cdx.json"
LOG4J = "pkg:maven/org.apache.logging.log4j/log4j-core@2.14.1"


@pytest.fixture
def sbom() -> dict:
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


@pytest.fixture
def demo(client: TestClient) -> None:
    """Usa os dados de demonstração em vez da internet."""
    client.app.dependency_overrides[get_vuln_sources] = DemoSources


def _product(client: TestClient, headers: dict[str, str]) -> str:
    r = client.post(
        "/api/v1/assets",
        json={"name": "Gateway GW-200", "kind": "product", "version": "3.1.0"},
        headers=headers,
    )
    return r.json()["id"]


# ------------------------------------------------------------------ SBOM


def test_parse_cyclonedx_includes_nested_and_groups(sbom: dict) -> None:
    comps = {c.name: c for c in parse_cyclonedx(sbom)}
    assert "org.apache.logging.log4j/log4j-core" in comps
    assert "lodash" in comps  # componente aninhado
    assert comps["bootloader-gw"].purl is None


def test_parse_rejects_other_formats() -> None:
    with pytest.raises(SbomError):
        parse_cyclonedx({"spdxVersion": "SPDX-2.3"})


def test_import_sbom_and_reimport(client: TestClient, auth, sbom: dict) -> None:
    asset_id = _product(client, auth)
    r = client.post(f"/api/v1/assets/{asset_id}/sbom", json=sbom, headers=auth)
    assert r.status_code == 200, r.text
    assert r.json() == {"added": 7, "updated": 0, "removed": 0, "total": 7, "with_purl": 6}

    sbom["components"] = sbom["components"][:2]  # nova versão com menos componentes
    r = client.post(f"/api/v1/assets/{asset_id}/sbom", json=sbom, headers=auth)
    assert r.json()["removed"] == 5
    assert len(client.get(f"/api/v1/assets/{asset_id}/components", headers=auth).json()) == 2


def test_invalid_sbom_is_422(client: TestClient, auth) -> None:
    asset_id = _product(client, auth)
    r = client.post(f"/api/v1/assets/{asset_id}/sbom", json={"foo": 1}, headers=auth)
    assert r.status_code == 422
    assert "CycloneDX" in r.json()["detail"]


def test_sbom_of_other_org_is_404(client: TestClient, make_user, sbom: dict) -> None:
    a = make_user(email="a@a.pt", org="Empresa A")
    b = make_user(email="b@b.pt", org="Empresa B")
    asset_id = _product(client, a)
    assert client.post(f"/api/v1/assets/{asset_id}/sbom", json=sbom, headers=b).status_code == 404
    assert client.post(f"/api/v1/assets/{asset_id}/scan", headers=b).status_code == 404


# ------------------------------------------------------------------ análise


def test_scan_finds_vulnerabilities_and_alerts(client: TestClient, auth, sbom, demo) -> None:
    asset_id = _product(client, auth)
    client.post(f"/api/v1/assets/{asset_id}/sbom", json=sbom, headers=auth)

    r = client.post(f"/api/v1/assets/{asset_id}/scan", headers=auth)
    assert r.status_code == 200, r.text
    result = r.json()
    assert result["vulnerabilities_found"] == 5
    assert result["new_findings"] == 5
    assert result["exploited"] == 1  # Log4Shell está no KEV
    # 1 alerta crítico (KEV) + 2 altos (CVSS >= 9: PyYAML e Django)
    assert result["alerts_created"] == 3

    findings = client.get(f"/api/v1/assets/{asset_id}/findings", headers=auth).json()
    assert findings[0]["vulnerability"]["cve_id"] == "CVE-2021-44228"  # o mais urgente primeiro
    assert findings[0]["vulnerability"]["kev"] is True
    assert findings[0]["vulnerability"]["cvss_score"] == 10.0
    assert findings[0]["vulnerability"]["fixed_versions"] == ["2.15.0"]

    alerts = client.get("/api/v1/alerts", params={"severity": "critical"}, headers=auth).json()
    assert len(alerts) == 1 and alerts[0]["source"] == "products"


def test_scan_twice_does_not_duplicate(client: TestClient, auth, sbom, demo) -> None:
    asset_id = _product(client, auth)
    client.post(f"/api/v1/assets/{asset_id}/sbom", json=sbom, headers=auth)
    client.post(f"/api/v1/assets/{asset_id}/scan", headers=auth)
    second = client.post(f"/api/v1/assets/{asset_id}/scan", headers=auth).json()
    assert second["new_findings"] == 0 and second["alerts_created"] == 0


def test_scan_without_purls_warns(client: TestClient, auth, demo) -> None:
    asset_id = _product(client, auth)
    bom = {"bomFormat": "CycloneDX", "components": [{"name": "fw", "version": "1"}]}
    client.post(f"/api/v1/assets/{asset_id}/sbom", json=bom, headers=auth)
    r = client.post(f"/api/v1/assets/{asset_id}/scan", headers=auth).json()
    assert r["components_checked"] == 0 and r["warnings"]


# ------------------------------------------------------------------ CRA


def test_cra_clock_starts_when_confirmed(client: TestClient, auth, sbom, demo) -> None:
    asset_id = _product(client, auth)
    client.post(f"/api/v1/assets/{asset_id}/sbom", json=sbom, headers=auth)
    client.post(f"/api/v1/assets/{asset_id}/scan", headers=auth)
    log4shell = client.get(f"/api/v1/assets/{asset_id}/findings", headers=auth).json()[0]
    url = f"/api/v1/findings/{log4shell['id']}"

    draft = client.get(f"{url}/cra-draft", headers=auth).json()
    assert draft["reportable"] is False  # ainda não confirmado
    assert draft["deadlines"]["early_warning_due"] is None

    updated = client.patch(url, json={"status": "affected"}, headers=auth).json()
    assert updated["aware_at"] is not None

    draft = client.get(f"{url}/cra-draft", headers=auth).json()
    assert draft["reportable"] is True
    assert draft["deadlines"]["early_warning_due"] is not None
    assert "CVE-2021-44228" in draft["text"]
    assert "2.15.0" in draft["text"]


def test_not_affected_is_not_reportable(client: TestClient, auth, sbom, demo) -> None:
    asset_id = _product(client, auth)
    client.post(f"/api/v1/assets/{asset_id}/sbom", json=sbom, headers=auth)
    client.post(f"/api/v1/assets/{asset_id}/scan", headers=auth)
    f = client.get(f"/api/v1/assets/{asset_id}/findings", headers=auth).json()[0]
    client.patch(f"/api/v1/findings/{f['id']}", json={"status": "not_affected"}, headers=auth)
    draft = client.get(f"/api/v1/findings/{f['id']}/cra-draft", headers=auth).json()
    assert draft["reportable"] is False


def test_finding_of_other_org_is_404(client: TestClient, make_user, sbom, demo) -> None:
    a = make_user(email="a@a.pt", org="Empresa A")
    b = make_user(email="b@b.pt", org="Empresa B")
    asset_id = _product(client, a)
    client.post(f"/api/v1/assets/{asset_id}/sbom", json=sbom, headers=a)
    client.post(f"/api/v1/assets/{asset_id}/scan", headers=a)
    f = client.get(f"/api/v1/assets/{asset_id}/findings", headers=a).json()[0]
    assert client.get(f"/api/v1/findings/{f['id']}/cra-draft", headers=b).status_code == 404
    patch = client.patch(f"/api/v1/findings/{f['id']}", json={"status": "fixed"}, headers=b)
    assert patch.status_code == 404


# ------------------------------------------------------------------ clientes reais (sem rede)


def test_live_sources_parse_real_api_shapes() -> None:
    """Simula as respostas da OSV, da FIRST e da CISA com o formato real das APIs."""

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/querybatch"):
            return httpx.Response(
                200, json={"results": [{"vulns": [{"id": "GHSA-jfh8-c2jp-5v3q"}]}]}
            )
        if "/vulns/" in url:
            return httpx.Response(
                200,
                json={
                    "id": "GHSA-jfh8-c2jp-5v3q",
                    "aliases": ["CVE-2021-44228"],
                    "summary": "Log4Shell",
                    "severity": [
                        {"type": "CVSS_V3", "score": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H"}
                    ],
                    "affected": [
                        {"ranges": [{"events": [{"introduced": "2.0"}, {"fixed": "2.15.0"}]}]}
                    ],
                },
            )
        if "epss" in url:
            return httpx.Response(
                200,
                json={"data": [{"cve": "CVE-2021-44228", "epss": "0.944", "percentile": "0.999"}]},
            )
        return httpx.Response(
            200, json={"vulnerabilities": [{"cveID": "CVE-2021-44228", "dateAdded": "2021-12-10"}]}
        )

    LiveSources._kev_cache = None
    src = LiveSources(httpx.Client(transport=httpx.MockTransport(handler)))
    assert src.query_purls([LOG4J]) == {LOG4J: ["GHSA-jfh8-c2jp-5v3q"]}
    rec = src.get_vulnerability("GHSA-jfh8-c2jp-5v3q")
    assert rec.cve_id == "CVE-2021-44228" and rec.cvss_score == 10.0
    assert rec.fixed_versions == ["2.15.0"]
    assert src.epss(["CVE-2021-44228"]) == {"CVE-2021-44228": (0.944, 0.999)}
    assert src.kev() == {"CVE-2021-44228": "2021-12-10"}
    LiveSources._kev_cache = None


def test_scan_survives_source_failure(client: TestClient, auth, sbom) -> None:
    class Broken(DemoSources):
        def kev(self) -> dict[str, str]:
            raise httpx.ConnectError("sem rede")

    client.app.dependency_overrides[get_vuln_sources] = Broken
    asset_id = _product(client, auth)
    client.post(f"/api/v1/assets/{asset_id}/sbom", json=sbom, headers=auth)
    r = client.post(f"/api/v1/assets/{asset_id}/scan", headers=auth).json()
    assert r["new_findings"] == 5
    assert any("KEV" in w for w in r["warnings"])
