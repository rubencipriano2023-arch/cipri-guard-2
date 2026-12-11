"""Fontes públicas de vulnerabilidades.

- OSV (osv.dev): que vulnerabilidades afetam cada componente (por Package URL).
- FIRST EPSS: probabilidade de uma vulnerabilidade ser explorada nos próximos 30 dias.
- CISA KEV: catálogo de vulnerabilidades que se sabe estarem a ser exploradas.

`LiveSources` vai à internet. `DemoSources` usa um ficheiro local, para
demonstrações e para trabalhar sem rede. As duas têm a mesma interface.
"""

import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import httpx
from cvss import CVSS3, CVSS4

from app.core.config import get_settings

log = logging.getLogger(__name__)

DEMO_FILE = Path(__file__).resolve().parent.parent / "data" / "demo_vulns.json"


@dataclass
class VulnRecord:
    source_id: str
    cve_id: str | None
    summary: str | None
    cvss_score: float | None
    cvss_vector: str | None
    fixed_versions: list[str] = field(default_factory=list)
    references: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)


class VulnSources(Protocol):
    def query_purls(self, purls: list[str]) -> dict[str, list[str]]:
        """Para cada Package URL, os ids das vulnerabilidades que o afetam."""
        ...

    def get_vulnerability(self, vuln_id: str) -> VulnRecord: ...

    def epss(self, cve_ids: list[str]) -> dict[str, tuple[float, float]]:
        """CVE -> (probabilidade EPSS, percentil)."""
        ...

    def kev(self) -> dict[str, str]:
        """CVE -> data em que entrou no catálogo KEV."""
        ...


# ----------------------------------------------------------------- parsing OSV


def _cvss_from_osv(severity: list[dict[str, Any]]) -> tuple[float | None, str | None]:
    by_type = {s.get("type"): s.get("score") for s in severity if isinstance(s, dict)}
    for kind, parser in (("CVSS_V3", CVSS3), ("CVSS_V4", CVSS4)):
        vector = by_type.get(kind)
        if vector:
            try:
                return float(parser(vector).base_score), vector
            except Exception:  # noqa: BLE001 — vetor mal formado não deve parar a análise
                log.warning("Vetor CVSS inválido: %s", vector)
    return None, None


def parse_osv_vulnerability(data: dict[str, Any]) -> VulnRecord:
    vuln_id = str(data["id"])
    aliases = [str(a) for a in data.get("aliases") or []]
    cve = (
        vuln_id
        if vuln_id.startswith("CVE-")
        else next((a for a in aliases if a.startswith("CVE-")), None)
    )
    score, vector = _cvss_from_osv(data.get("severity") or [])
    fixed: list[str] = []
    for affected in data.get("affected") or []:
        for rng in affected.get("ranges") or []:
            for event in rng.get("events") or []:
                if "fixed" in event and event["fixed"] not in fixed:
                    fixed.append(str(event["fixed"]))
    summary = data.get("summary") or (data.get("details") or "")[:500] or None
    refs = [r["url"] for r in data.get("references") or [] if isinstance(r, dict) and r.get("url")]
    return VulnRecord(
        source_id=vuln_id,
        cve_id=cve,
        summary=summary,
        cvss_score=score,
        cvss_vector=vector,
        fixed_versions=fixed,
        references=refs[:5],
        raw=data,
    )


# ----------------------------------------------------------------- fontes


class LiveSources:
    """Consulta as APIs públicas. Um cliente HTTP pode ser injetado nos testes."""

    _kev_cache: tuple[float, dict[str, str]] | None = None
    KEV_TTL_SECONDS = 6 * 3600

    def __init__(self, client: httpx.Client | None = None) -> None:
        self.settings = get_settings()
        self.client = client or httpx.Client(timeout=self.settings.http_timeout_seconds)

    def query_purls(self, purls: list[str]) -> dict[str, list[str]]:
        result: dict[str, list[str]] = {}
        for start in range(0, len(purls), 500):
            chunk = purls[start : start + 500]
            body = {"queries": [{"package": {"purl": p}} for p in chunk]}
            r = self.client.post(f"{self.settings.osv_api_url}/querybatch", json=body)
            r.raise_for_status()
            for purl, item in zip(chunk, r.json().get("results", []), strict=False):
                result[purl] = [v["id"] for v in (item or {}).get("vulns", []) or []]
        return result

    def get_vulnerability(self, vuln_id: str) -> VulnRecord:
        r = self.client.get(f"{self.settings.osv_api_url}/vulns/{vuln_id}")
        r.raise_for_status()
        return parse_osv_vulnerability(r.json())

    def epss(self, cve_ids: list[str]) -> dict[str, tuple[float, float]]:
        out: dict[str, tuple[float, float]] = {}
        for start in range(0, len(cve_ids), 100):
            chunk = cve_ids[start : start + 100]
            r = self.client.get(self.settings.epss_api_url, params={"cve": ",".join(chunk)})
            r.raise_for_status()
            for row in r.json().get("data", []):
                out[row["cve"]] = (float(row["epss"]), float(row["percentile"]))
        return out

    def kev(self) -> dict[str, str]:
        cached = LiveSources._kev_cache
        if cached and time.time() - cached[0] < self.KEV_TTL_SECONDS:
            return cached[1]
        r = self.client.get(self.settings.kev_feed_url)
        r.raise_for_status()
        data = {v["cveID"]: v.get("dateAdded", "") for v in r.json().get("vulnerabilities", [])}
        LiveSources._kev_cache = (time.time(), data)
        return data


class DemoSources:
    """Dados locais de demonstração (valores aproximados, não usar em produção)."""

    def __init__(self, path: Path = DEMO_FILE) -> None:
        self.data = json.loads(path.read_text(encoding="utf-8"))

    def query_purls(self, purls: list[str]) -> dict[str, list[str]]:
        return {p: list(self.data["purls"].get(p, [])) for p in purls}

    def get_vulnerability(self, vuln_id: str) -> VulnRecord:
        return parse_osv_vulnerability(self.data["vulns"][vuln_id])

    def epss(self, cve_ids: list[str]) -> dict[str, tuple[float, float]]:
        return {c: tuple(self.data["epss"][c]) for c in cve_ids if c in self.data["epss"]}  # type: ignore[misc]

    def kev(self) -> dict[str, str]:
        return dict(self.data["kev"])


def get_vuln_sources() -> VulnSources:
    """Dependência do FastAPI: escolhe a fonte conforme CIPRI_VULN_SOURCE."""
    return DemoSources() if get_settings().vuln_source == "demo" else LiveSources()
