"""Alerta de segurança.

Nesta fase os alertas são criados à mão ou pela API. Mais tarde, os módulos
criam-nos automaticamente (vulnerabilidade explorada, telemetria anómala...).
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TimestampMixin, str_enum
from app.models.asset import Asset


class AlertSeverity(enum.StrEnum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(enum.StrEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class AlertSource(enum.StrEnum):
    MANUAL = "manual"
    PRODUCTS = "products"  # módulo CRA (fase 2)
    FLEETS = "fleets"  # módulo drones e robôs (fase 3)


class Alert(IdMixin, TimestampMixin, Base):
    __tablename__ = "alerts"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("assets.id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[AlertSeverity] = mapped_column(str_enum(AlertSeverity))
    status: Mapped[AlertStatus] = mapped_column(
        str_enum(AlertStatus), default=AlertStatus.OPEN, index=True
    )
    source: Mapped[AlertSource] = mapped_column(str_enum(AlertSource), default=AlertSource.MANUAL)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    asset: Mapped[Asset | None] = relationship()
