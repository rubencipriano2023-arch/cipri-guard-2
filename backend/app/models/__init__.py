"""Modelos da base de dados (núcleo da plataforma).

Importar tudo aqui garante que o Alembic e os testes veem todas as tabelas.
"""

from app.models.alert import Alert, AlertSeverity, AlertSource, AlertStatus
from app.models.asset import Asset, AssetKind, Criticality
from app.models.audit import AuditLog
from app.models.component import Component
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.models.vulnerability import Finding, FindingStatus, Vulnerability

__all__ = [
    "Alert",
    "AlertSeverity",
    "AlertSource",
    "AlertStatus",
    "Asset",
    "AssetKind",
    "AuditLog",
    "Component",
    "Criticality",
    "Finding",
    "FindingStatus",
    "Organization",
    "User",
    "UserRole",
    "Vulnerability",
]
