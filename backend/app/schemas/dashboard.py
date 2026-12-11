from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_assets: int
    assets_by_kind: dict[str, int]
    open_alerts: int
    open_alerts_by_severity: dict[str, int]
