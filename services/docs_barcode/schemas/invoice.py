from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ExtractedItem(BaseModel):
    """A single product line extracted from an invoice PDF."""

    raw_line: str
    quantity: float
    product_name: str
    price: float | None = None
    matched_product_id: str | None = None
    matched_product_name: str | None = None
    match_score: float | None = None
    needs_review: bool = False
    barcode: str = ""


class InvoiceUploadResponse(BaseModel):
    """Response after uploading an invoice PDF."""

    id: UUID
    filename: str
    status: str
    items: list[ExtractedItem] = []

    model_config = ConfigDict(from_attributes=True)


class InvoiceResponse(BaseModel):
    """Full invoice data including extracted and matched items."""

    id: UUID
    filename: str
    status: str
    items: list[ExtractedItem] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InvoiceListResponse(BaseModel):
    """Paginated list of invoices."""

    items: list[InvoiceResponse]
    total: int
    page: int
    size: int


class ProcessResponse(BaseModel):
    """Response after matching invoice items against the catalog."""

    message: str
    processed_count: int
    reviewed_count: int
