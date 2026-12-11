import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import AssetKind, Criticality


class AssetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    kind: AssetKind
    version: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=5000)
    criticality: Criticality = Criticality.MEDIUM


class AssetUpdate(BaseModel):
    """Todos os campos são opcionais: só muda o que vier no pedido."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    kind: AssetKind | None = None
    version: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=5000)
    criticality: Criticality | None = None


class AssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    kind: AssetKind
    version: str | None
    description: str | None
    criticality: Criticality
    created_at: datetime
    updated_at: datetime
