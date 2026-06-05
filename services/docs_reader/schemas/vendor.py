from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VendorCreate(BaseModel):
    code: str = Field(..., max_length=50)
    name: str = Field(..., max_length=200)
    zone: str | None = Field(None, max_length=200)


class VendorUpdate(BaseModel):
    name: str = Field(..., max_length=200)
    zone: str | None = Field(None, max_length=200)


class VendorResponse(BaseModel):
    id: UUID
    code: str
    name: str
    zone: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
