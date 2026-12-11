"""CRUD de ativos.

Regra de segurança mais importante deste ficheiro: todas as consultas filtram
pela organização do utilizador. Um ativo de outra empresa responde 404, como
se não existisse, para não revelar que o id é válido.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select

from app.api.deps import CurrentUser, DbSession, Manager
from app.models import Asset, AssetKind, User
from app.schemas.asset import AssetCreate, AssetRead, AssetUpdate
from app.services import audit

router = APIRouter(prefix="/assets", tags=["assets"])


def get_owned_asset(db: DbSession, user: User, asset_id: uuid.UUID) -> Asset:
    asset = db.scalar(
        select(Asset).where(Asset.id == asset_id, Asset.organization_id == user.organization_id)
    )
    if asset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ativo não encontrado.")
    return asset


@router.get("", response_model=list[AssetRead])
def list_assets(
    db: DbSession,
    user: CurrentUser,
    response: Response,
    kind: AssetKind | None = None,
    q: Annotated[str | None, Query(max_length=100, description="Pesquisa no nome")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Asset]:
    stmt = select(Asset).where(Asset.organization_id == user.organization_id)
    if kind:
        stmt = stmt.where(Asset.kind == kind)
    if q:
        pattern = f"%{q.lower()}%"
        stmt = stmt.where(
            or_(func.lower(Asset.name).like(pattern), func.lower(Asset.description).like(pattern))
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    response.headers["X-Total-Count"] = str(total)
    stmt = stmt.order_by(Asset.created_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt))


@router.post("", response_model=AssetRead, status_code=status.HTTP_201_CREATED)
def create_asset(body: AssetCreate, db: DbSession, user: CurrentUser) -> Asset:
    asset = Asset(organization_id=user.organization_id, **body.model_dump())
    db.add(asset)
    db.flush()
    audit.record(db, user, "asset.created", "asset", asset.id, {"name": asset.name})
    db.commit()
    return asset


@router.get("/{asset_id}", response_model=AssetRead)
def get_asset(asset_id: uuid.UUID, db: DbSession, user: CurrentUser) -> Asset:
    return get_owned_asset(db, user, asset_id)


@router.patch("/{asset_id}", response_model=AssetRead)
def update_asset(asset_id: uuid.UUID, body: AssetUpdate, db: DbSession, user: CurrentUser) -> Asset:
    asset = get_owned_asset(db, user, asset_id)
    changes = body.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(asset, field, value)
    audit.record(db, user, "asset.updated", "asset", asset.id, {"fields": sorted(changes.keys())})
    db.commit()
    return asset


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(asset_id: uuid.UUID, db: DbSession, user: Manager) -> None:
    asset = get_owned_asset(db, user, asset_id)
    audit.record(db, user, "asset.deleted", "asset", asset.id, {"name": asset.name})
    db.delete(asset)
    db.commit()
