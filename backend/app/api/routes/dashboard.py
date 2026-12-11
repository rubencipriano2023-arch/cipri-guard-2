from fastapi import APIRouter
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession
from app.models import Alert, AlertStatus, Asset
from app.schemas.dashboard import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def summary(db: DbSession, user: CurrentUser) -> DashboardSummary:
    org = user.organization_id
    by_kind = dict(
        db.execute(
            select(Asset.kind, func.count())
            .where(Asset.organization_id == org)
            .group_by(Asset.kind)
        ).all()
    )
    by_severity = dict(
        db.execute(
            select(Alert.severity, func.count())
            .where(Alert.organization_id == org, Alert.status != AlertStatus.RESOLVED)
            .group_by(Alert.severity)
        ).all()
    )
    return DashboardSummary(
        total_assets=sum(by_kind.values()),
        assets_by_kind={k.value: v for k, v in by_kind.items()},
        open_alerts=sum(by_severity.values()),
        open_alerts_by_severity={k.value: v for k, v in by_severity.items()},
    )
