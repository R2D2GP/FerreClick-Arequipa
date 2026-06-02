from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class VendorCreate(BaseModel):
    code: str
    name: str
    zone: str | None = None


class VendorUpdate(BaseModel):
    name: str
    zone: str | None = None


class VendorResponse(BaseModel):
    id: UUID
    code: str
    name: str
    zone: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
