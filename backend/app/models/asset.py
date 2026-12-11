"""Ativo protegido pela plataforma.

É o conceito comum aos dois módulos:
- Módulo Produtos (CRA): um produto com software que a empresa vende.
- Módulo Frotas: um drone ou robô em operação.
"""

import enum
import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, str_enum


class AssetKind(enum.StrEnum):
    PRODUCT = "product"
    DEVICE = "device"
    DRONE = "drone"
    ROBOT = "robot"
    SERVICE = "service"


class Criticality(enum.StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Asset(IdMixin, TimestampMixin, Base):
    __tablename__ = "assets"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    kind: Mapped[AssetKind] = mapped_column(str_enum(AssetKind))
    version: Mapped[str | None] = mapped_column(String(50))
    description: Mapped[str | None] = mapped_column(Text)
    criticality: Mapped[Criticality] = mapped_column(
        str_enum(Criticality), default=Criticality.MEDIUM
    )
