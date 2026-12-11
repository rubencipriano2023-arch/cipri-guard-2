import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.api.routes.assets import get_owned_asset
from app.db.base import utcnow
from app.models import Alert, AlertSeverity, AlertStatus, User
from app.schemas.alert import AlertCreate, AlertRead, AlertStatusUpdate
from app.services import audit

router = APIRouter(prefix="/alerts", tags=["alerts"])


def get_owned_alert(db: DbSession, user: User, alert_id: uuid.UUID) -> Alert:
    alert = db.scalar(
        select(Alert).where(Alert.id == alert_id, Alert.organization_id == user.organization_id)
    )
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alerta não encontrado.")
    return alert


@router.get("", response_model=list[AlertRead])
def list_alerts(
    db: DbSession,
    user: CurrentUser,
    status_filter: Annotated[AlertStatus | None, Query(alias="status")] = None,
    severity: AlertSeverity | None = None,
    asset_id: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Alert]:
    stmt = select(Alert).where(Alert.organization_id == user.organization_id)
    if status_filter:
        stmt = stmt.where(Alert.status == status_filter)
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    if asset_id:
        stmt = stmt.where(Alert.asset_id == asset_id)
    stmt = stmt.order_by(Alert.created_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt))


@router.post("", response_model=AlertRead, status_code=status.HTTP_201_CREATED)
def create_alert(body: AlertCreate, db: DbSession, user: CurrentUser) -> Alert:
    if body.asset_id is not None:
        # Impede ligar um alerta a um ativo de outra empresa.
        get_owned_asset(db, user, body.asset_id)
    alert = Alert(organization_id=user.organization_id, **body.model_dump())
    db.add(alert)
    db.flush()
    audit.record(db, user, "alert.created", "alert", alert.id, {"severity": alert.severity.value})
    db.commit()
    return alert


@router.get("/{alert_id}", response_model=AlertRead)
def get_alert(alert_id: uuid.UUID, db: DbSession, user: CurrentUser) -> Alert:
    return get_owned_alert(db, user, alert_id)


@router.patch("/{alert_id}/status", response_model=AlertRead)
def update_alert_status(
    alert_id: uuid.UUID, body: AlertStatusUpdate, db: DbSession, user: CurrentUser
) -> Alert:
    alert = get_owned_alert(db, user, alert_id)
    previous = alert.status
    alert.status = body.status
    alert.resolved_at = utcnow() if body.status == AlertStatus.RESOLVED else None
    audit.record(
        db,
        user,
        "alert.status_changed",
        "alert",
        alert.id,
        {"from": previous.value, "to": body.status.value},
    )
    db.commit()
    return alert
