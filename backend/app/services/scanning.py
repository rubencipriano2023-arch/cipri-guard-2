"""Procura de vulnerabilidades nos componentes de um produto.

Fluxo:
1. Para cada componente com Package URL, pergunta à OSV que vulnerabilidades o afetam.
2. Guarda (ou atualiza) os detalhes de cada vulnerabilidade.
3. Junta a probabilidade de exploração (EPSS) e a marca de "explorada" (CISA KEV).
4. Cria um Finding por cada par componente/vulnerabilidade novo.
5. Cria alertas automáticos para o que é urgente.
"""

import logging
from dataclasses import dataclass, field
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.models import (
    Alert,
    AlertSeverity,
    AlertSource,
    Asset,
    Component,
    Finding,
    User,
    Vulnerability,
)
from app.services import audit
from app.services.vulndata import VulnRecord, VulnSources

log = logging.getLogger(__name__)

REFRESH_AFTER = timedelta(hours=24)
CRITICAL_CVSS = 9.0


@dataclass
class ScanResult:
    components_checked: int = 0
    vulnerabilities_found: int = 0
    new_findings: int = 0
    exploited: int = 0
    alerts_created: int = 0
    warnings: list[str] = field(default_factory=list)


def _apply(vuln: Vulnerability, rec: VulnRecord) -> None:
    vuln.cve_id = rec.cve_id
    vuln.summary = rec.summary
    vuln.cvss_score = rec.cvss_score
    vuln.cvss_vector = rec.cvss_vector
    vuln.fixed_versions = rec.fixed_versions
    vuln.references = rec.references
    vuln.raw = rec.raw


def _upsert_vulnerabilities(
    db: Session, sources: VulnSources, ids: set[str], result: ScanResult
) -> dict[str, Vulnerability]:
    existing = {
        v.source_id: v
        for v in db.scalars(select(Vulnerability).where(Vulnerability.source_id.in_(ids)))
    }
    now = utcnow()
    for vuln_id in ids:
        vuln = existing.get(vuln_id)
        updated = vuln.updated_at if vuln else None
        if updated is not None and updated.tzinfo is None:  # SQLite devolve datas sem fuso
            updated = updated.replace(tzinfo=now.tzinfo)
        if vuln and updated and now - updated < REFRESH_AFTER:
            continue
        try:
            rec = sources.get_vulnerability(vuln_id)
        except Exception as exc:  # noqa: BLE001 — uma falha não deve parar a análise toda
            result.warnings.append(f"Não foi possível obter {vuln_id}: {exc}")
            continue
        if vuln is None:
            vuln = Vulnerability(source_id=vuln_id)
            db.add(vuln)
            existing[vuln_id] = vuln
        _apply(vuln, rec)
        vuln.updated_at = now
    db.flush()
    return existing


def _enrich(db: Session, sources: VulnSources, vulns: list[Vulnerability], r: ScanResult) -> None:
    cves = sorted({v.cve_id for v in vulns if v.cve_id})
    if not cves:
        return
    try:
        scores = sources.epss(cves)
    except Exception as exc:  # noqa: BLE001
        scores = {}
        r.warnings.append(f"EPSS indisponível: {exc}")
    try:
        kev = sources.kev()
    except Exception as exc:  # noqa: BLE001
        kev = {}
        r.warnings.append(f"Catálogo KEV indisponível: {exc}")
    for v in vulns:
        if v.cve_id in scores:
            v.epss, v.epss_percentile = scores[v.cve_id]
        if v.cve_id in kev:
            v.kev = True
            v.kev_date_added = kev[v.cve_id]


def _alert_for(
    finding: Finding, asset: Asset, comp: Component, vuln: Vulnerability
) -> Alert | None:
    label = vuln.cve_id or vuln.source_id
    where = f"{comp.name} {comp.version}".strip()
    if vuln.kev:
        return Alert(
            organization_id=asset.organization_id,
            asset_id=asset.id,
            title=f"Vulnerabilidade explorada ativamente: {label} em {where}",
            description=(
                f"{vuln.summary or ''}\n\n"
                "Está no catálogo CISA KEV de vulnerabilidades exploradas. Confirma já se afeta "
                f"o produto «{asset.name}». Se afetar, o CRA exige um alerta inicial em 24 horas "
                "e uma notificação em 72 horas, a contar do momento em que a empresa toma "
                "conhecimento."
            ).strip(),
            severity=AlertSeverity.CRITICAL,
            source=AlertSource.PRODUCTS,
        )
    if vuln.cvss_score is not None and vuln.cvss_score >= CRITICAL_CVSS:
        return Alert(
            organization_id=asset.organization_id,
            asset_id=asset.id,
            title=f"Vulnerabilidade crítica (CVSS {vuln.cvss_score:.1f}): {label} em {where}",
            description=vuln.summary,
            severity=AlertSeverity.HIGH,
            source=AlertSource.PRODUCTS,
        )
    return None


def scan_asset(db: Session, user: User, asset: Asset, sources: VulnSources) -> ScanResult:
    result = ScanResult()
    components = list(
        db.scalars(
            select(Component).where(Component.asset_id == asset.id, Component.purl.is_not(None))
        )
    )
    result.components_checked = len(components)
    if not components:
        result.warnings.append("Nenhum componente com Package URL (purl) para analisar.")
        return result

    try:
        matches = sources.query_purls([c.purl for c in components if c.purl])
    except Exception as exc:  # noqa: BLE001
        result.warnings.append(f"Não foi possível consultar a OSV: {exc}")
        return result

    all_ids = {vid for ids in matches.values() for vid in ids}
    vulns = _upsert_vulnerabilities(db, sources, all_ids, result)
    _enrich(db, sources, list(vulns.values()), result)

    existing_pairs = {
        (f.component_id, f.vulnerability_id)
        for f in db.scalars(select(Finding).where(Finding.asset_id == asset.id))
    }
    for comp in components:
        for vid in matches.get(comp.purl or "", []):
            vuln = vulns.get(vid)
            if vuln is None:
                continue
            result.vulnerabilities_found += 1
            if vuln.kev:
                result.exploited += 1
            if (comp.id, vuln.id) in existing_pairs:
                continue
            finding = Finding(
                organization_id=asset.organization_id,
                asset_id=asset.id,
                component_id=comp.id,
                vulnerability_id=vuln.id,
            )
            db.add(finding)
            existing_pairs.add((comp.id, vuln.id))
            result.new_findings += 1
            alert = _alert_for(finding, asset, comp, vuln)
            if alert is not None:
                db.add(alert)
                result.alerts_created += 1

    audit.record(
        db,
        user,
        "asset.scanned",
        "asset",
        asset.id,
        {
            "components": result.components_checked,
            "vulnerabilities": result.vulnerabilities_found,
            "new_findings": result.new_findings,
            "exploited": result.exploited,
        },
    )
    db.commit()
    return result
