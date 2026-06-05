from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class VendorInfo(BaseModel):
    """Extracted vendor information from a PDF note."""

    code: str
    name: str
    zone: str | None = None


class DocumentUploadResponse(BaseModel):
    """Response after uploading a PDF document."""

    id: UUID
    filename: str
    original_filename: str = ""
    status: str

    model_config = ConfigDict(from_attributes=True)


class DocumentResponse(BaseModel):
    """Full document data including extracted fields."""

    id: UUID
    filename: str
    original_filename: str | None = None
    vendor: str | None
    client_name: str | None
    total: float | None
    date: str | None
    address: str | None
    zone: str | None
    note_number: str | None
    is_duplicate: bool
    status: str
    created_at: datetime
    items: list[str] = []

    model_config = ConfigDict(from_attributes=True)


class DocumentListResponse(BaseModel):
    """Paginated list of documents."""

    items: list[DocumentResponse]
    total: int
    page: int
    size: int
    missing: list[str] = []


class ProcessResponse(BaseModel):
    """Response after re-processing documents."""

    message: str
    processed_count: int
    duplicate_count: int
    export_url: str | None = None
