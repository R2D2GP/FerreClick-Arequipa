import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NormalizedProduct(BaseModel):
    producto: str = Field(..., min_length=1, max_length=300)
    cantidad: int = Field(..., ge=0)
    unidad: str = Field(..., min_length=1, max_length=20)


class MatchResult(BaseModel):
    raw_product: str
    normalized_name: str | None = None
    product_id: str | None = None
    product_name: str | None = None
    requested_qty: int = 0
    requested_unit: str = "UNIDAD"
    converted_qty: float = 0
    converted_unit: str = "UNIDAD"
    unit_price: float | None = None
    total_price: float | None = None
    match_score: float | None = None
    matched: bool = False


class ProcessRequest(BaseModel):
    texto: str = Field(..., min_length=1, max_length=5000)
    mode: str = Field(default="auto", pattern=r"^(auto|ips|nota)$")


class ProcessItem(BaseModel):
    producto: str
    cantidad: int
    unidad: str
    producto_exacto: str | None = None
    product_id: str | None = None
    cantidad_bolsita: int | None = None
    cantidad_bolson: int | None = None
    precio: float | None = None
    score: float | None = None
    matched: bool = False
    converted_qty: float | None = None
    converted_unit: str | None = None
    total_price: float | None = None


class ProcessResponse(BaseModel):
    items: list[ProcessItem]
    total_items: int
    subtotal: float
    matched_count: int
    unmatched_count: int
    client_id: str | None = None
    metadata_json: str | None = None


class QuoteItemCreate(BaseModel):
    raw_product: str
    normalized_name: str | None = None
    product_id: str | None = None
    product_name: str | None = None
    requested_qty: int = 0
    requested_unit: str = "UNIDAD"
    converted_qty: float = 0
    converted_unit: str = "UNIDAD"
    unit_price: float | None = None
    total_price: float | None = None
    match_score: float | None = None
    sort_order: int = 0


class QuoteCreate(BaseModel):
    raw_text: str = Field(..., min_length=1, max_length=5000)
    type: str = Field(default="cotizador_ips", pattern=r"^(cotizador_ips|nota_excel)$")
    items: list[QuoteItemCreate] = Field(default_factory=list)
    client_id: str | None = None
    metadata_json: str | None = None


class QuoteItemResponse(BaseModel):
    id: uuid.UUID
    raw_product: str
    normalized_name: str | None = None
    product_id: uuid.UUID | None = None
    product_name: str | None = None
    requested_qty: int
    requested_unit: str
    converted_qty: float
    converted_unit: str
    unit_price: float | None = None
    total_price: float | None = None
    match_score: float | None = None
    sort_order: int

    model_config = ConfigDict(from_attributes=True)


class QuoteResponse(BaseModel):
    id: uuid.UUID
    raw_text: str
    status: str
    type: str
    total_items: int
    subtotal: float
    client_id: uuid.UUID | None = None
    metadata_json: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    items: list[QuoteItemResponse] = []

    model_config = ConfigDict(from_attributes=True)


class QuoteListResponse(BaseModel):
    items: list[QuoteResponse]
    total: int
    page: int
    size: int


class NormalizeRequest(BaseModel):
    texto: str = Field(..., min_length=1, max_length=5000)


class NormalizeResponse(BaseModel):
    productos: list[NormalizedProduct]
    raw_llm: str | None = None


class CreateFromProcessRequest(BaseModel):
    texto: str = Field(..., min_length=1, max_length=5000)
    mode: str = Field(default="auto", pattern=r"^(auto|ips|nota)$")
    items: list[ProcessItem] = Field(default_factory=list)
    total_items: int = 0
    subtotal: float = 0.0
    matched_count: int = 0
    unmatched_count: int = 0
    client_id: str | None = None
    metadata_json: str | None = None
