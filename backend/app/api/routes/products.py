"""Módulo Produtos (CRA): SBOM, vulnerabilidades e notificações."""

import uuid
from dataclasses import asdict
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy import case, select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DbSession
from app.api.routes.assets import get_owned_asset
from app.db.base import utcnow
from app.models import Component, Finding, FindingStatus, User, Vulnerability
from app.schemas.products import (
    ComponentRead,
    CraDraftRead,
    FindingRead,
    FindingUpdate,
    SbomImportResult,
    ScanResultRead,
)
from app.services import audit
from app.services.cra import build_cra_draft
from app.services.sbom import SbomError, parse_cyclonedx
from app.services.scanning import scan_asset
from app.services.vulndata import VulnSources, get_vuln_sources

router = APIRouter(tags=["products"])

Sources = Annotated[VulnSources, Depends(get_vuln_sources)]


def get_owned_finding(db: DbSession, user: User, finding_id: uuid.UUID) -> Finding:
    finding = db.scalar(
        select(Finding)
        .options(selectinload(Finding.component), selectinload(Finding.vulnerability))
        .where(Finding.id == finding_id, Finding.organization_id == user.organization_id)
    )
    if finding is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vulnerabilidade não encontrada.")
    return finding


@router.post("/assets/{asset_id}/sbom", response_model=SbomImportResult)
def import_sbom(
    asset_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    document: Annotated[dict[str, Any], Body(description="SBOM CycloneDX em JSON")],
) -> SbomImportResult:
    """Carrega a SBOM do produto. Componentes que desaparecem da SBOM são removidos."""
    asset = get_owned_asset(db, user, asset_id)
    try:
        parsed = parse_cyclonedx(document)
    except SbomError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc

    current = {
        (c.name, c.version): c
        for c in db.scalars(select(Component).where(Component.asset_id == asset.id))
    }
    added = updated = 0
    seen: set[tuple[str, str]] = set()
    for p in parsed:
        key = (p.name, p.version)
        seen.add(key)
        comp = current.get(key)
        if comp is None:
            db.add(
                Component(
                    organization_id=asset.organization_id,
                    asset_id=asset.id,
                    name=p.name,
                    version=p.version,
                    purl=p.purl,
                    component_type=p.component_type,
                )
            )
            added += 1
        elif comp.purl != p.purl or comp.component_type != p.component_type:
            comp.purl, comp.component_type = p.purl, p.component_type
            updated += 1
    removed = 0
    for key, comp in current.items():
        if key not in seen:
            db.delete(comp)
            removed += 1

    audit.record(
        db,
        user,
        "sbom.imported",
        "asset",
        asset.id,
        {"added": added, "updated": updated, "removed": removed},
    )
    db.commit()
    return SbomImportResult(
        added=added,
        updated=updated,
        removed=removed,
        total=len(parsed),
        with_purl=sum(1 for p in parsed if p.purl),
    )


@router.get("/assets/{asset_id}/components", response_model=list[ComponentRead])
def list_components(asset_id: uuid.UUID, db: DbSession, user: CurrentUser) -> list[Component]:
    asset = get_owned_asset(db, user, asset_id)
    return list(
        db.scalars(select(Component).where(Component.asset_id == asset.id).order_by(Component.name))
    )


@router.post("/assets/{asset_id}/scan", response_model=ScanResultRead)
def scan(asset_id: uuid.UUID, db: DbSession, user: CurrentUser, sources: Sources) -> dict:
    """Procura vulnerabilidades conhecidas nos componentes do produto."""
    asset = get_owned_asset(db, user, asset_id)
    return asdict(scan_asset(db, user, asset, sources))


@router.get("/assets/{asset_id}/findings", response_model=list[FindingRead])
def list_findings(asset_id: uuid.UUID, db: DbSession, user: CurrentUser) -> list[Finding]:
    """Vulnerabilidades do produto, das mais urgentes para as menos urgentes."""
    asset = get_owned_asset(db, user, asset_id)
    stmt = (
        select(Finding)
        .join(Finding.vulnerability)
        .options(selectinload(Finding.component), selectinload(Finding.vulnerability))
        .where(Finding.asset_id == asset.id)
        .order_by(
            case(
                (Finding.status.in_([FindingStatus.FIXED, FindingStatus.NOT_AFFECTED]), 1), else_=0
            ),
            Vulnerability.kev.desc(),
            Vulnerability.cvss_score.desc(),
        )
    )
    return list(db.scalars(stmt))


@router.patch("/findings/{finding_id}", response_model=FindingRead)
def update_finding(
    finding_id: uuid.UUID, body: FindingUpdate, db: DbSession, user: CurrentUser
) -> Finding:
    finding = get_owned_finding(db, user, finding_id)
    changes = body.model_dump(exclude_unset=True)
    if "status" in changes and changes["status"] is not None:
        new_status = changes["status"]
        # O relógio do CRA começa quando a empresa confirma que o produto é afetado.
        if new_status == FindingStatus.AFFECTED and finding.aware_at is None:
            finding.aware_at = utcnow()
        if new_status == FindingStatus.FIXED and finding.fix_available_at is None:
            finding.fix_available_at = utcnow()
        finding.status = new_status
    if "notes" in changes:
        finding.notes = changes["notes"]
    if "fix_available_at" in changes:
        finding.fix_available_at = changes["fix_available_at"]
    audit.record(
        db,
        user,
        "finding.updated",
        "finding",
        finding.id,
        {k: str(v) for k, v in changes.items()},
    )
    db.commit()
    return finding


@router.get("/findings/{finding_id}/cra-draft", response_model=CraDraftRead)
def cra_draft(finding_id: uuid.UUID, db: DbSession, user: CurrentUser) -> dict:
    """Rascunho das notificações do artigo 14.º do CRA para esta vulnerabilidade."""
    finding = get_owned_finding(db, user, finding_id)
    asset = get_owned_asset(db, user, finding.asset_id)
    return asdict(build_cra_draft(finding, asset))
