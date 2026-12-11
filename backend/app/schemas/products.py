import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import FindingStatus


class SbomImportResult(BaseModel):
    added: int
    updated: int
    removed: int
    total: int
    with_purl: int


class ComponentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    version: str
    purl: str | None
    component_type: str


class VulnerabilityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source_id: str
    cve_id: str | None
    summary: str | None
    cvss_score: float | None
    epss: float | None
    epss_percentile: float | None
    kev: bool
    kev_date_added: str | None
    fixed_versions: list[str]
    references: list[str]


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: FindingStatus
    aware_at: datetime | None
    fix_available_at: datetime | None
    notes: str | None
    created_at: datetime
    component: ComponentRead
    vulnerability: VulnerabilityRead


class FindingUpdate(BaseModel):
    status: FindingStatus | None = None
    notes: str | None = Field(default=None, max_length=5000)
    fix_available_at: datetime | None = None


class ScanResultRead(BaseModel):
    components_checked: int
    vulnerabilities_found: int
    new_findings: int
    exploited: int
    alerts_created: int
    warnings: list[str]


class CraDeadlinesRead(BaseModel):
    aware_at: datetime | None
    early_warning_due: datetime | None
    notification_due: datetime | None
    final_report_due: datetime | None


class CraDraftRead(BaseModel):
    reportable: bool
    reason: str
    deadlines: CraDeadlinesRead
    text: str
