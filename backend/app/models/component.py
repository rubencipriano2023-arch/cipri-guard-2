"""Componente de software dentro de um produto (vem da SBOM).

Uma SBOM (Software Bill of Materials) é a "lista de ingredientes" de um
produto: as bibliotecas e versões que ele inclui.
"""

import uuid

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class Component(IdMixin, TimestampMixin, Base):
    __tablename__ = "components"
    __table_args__ = (UniqueConstraint("asset_id", "name", "version", name="uq_component_asset"),)

    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(300))
    version: Mapped[str] = mapped_column(String(100), default="")
    # Package URL, ex.: pkg:maven/org.apache.logging.log4j/log4j-core@2.14.1
    purl: Mapped[str | None] = mapped_column(String(500))
    component_type: Mapped[str] = mapped_column(String(50), default="library")
