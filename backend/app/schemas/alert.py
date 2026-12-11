import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import AlertSeverity, AlertSource, AlertStatus


class AlertCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=10000)
    severity: AlertSeverity
    asset_id: uuid.UUID | None = None


class AlertStatusUpdate(BaseModel):
    status: AlertStatus


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None
    severity: AlertSeverity
    status: AlertStatus
    source: AlertSource
    asset_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
