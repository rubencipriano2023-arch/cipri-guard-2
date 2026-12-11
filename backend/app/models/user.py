"""Utilizador de uma organização."""

import enum
import uuid

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TimestampMixin, str_enum
from app.models.organization import Organization


class UserRole(enum.StrEnum):
    OWNER = "owner"  # criou a conta da empresa
    ADMIN = "admin"  # pode apagar ativos e ver a auditoria
    MEMBER = "member"  # trabalho do dia a dia


class User(IdMixin, TimestampMixin, Base):
    __tablename__ = "users"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200))
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(str_enum(UserRole), default=UserRole.MEMBER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    organization: Mapped[Organization] = relationship()

    @property
    def can_manage(self) -> bool:
        return self.role in (UserRole.OWNER, UserRole.ADMIN)
