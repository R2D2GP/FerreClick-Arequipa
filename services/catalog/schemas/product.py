from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProductImportRow(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    PRODUCTO: str = Field(..., max_length=200)
    MARCA: str | None = Field(None, max_length=200)
    PRECIO: str | None = None
    UNIDAD: str | None = Field(None, max_length=50)
    CANTIDAD: str | None = None
    CATEGORÍA: str | None = Field(None, max_length=200)
    CÓDIGO: str | None = Field(None, max_length=100)
    CANTIDAD_POR_BOLSITA: str | None = Field(None, alias="CANTIDAD POR BOLSITA")
    CANTIDAD_POR_BOLSÓN: str | None = Field(None, alias="CANTIDAD POR BOLSÓN")
    ID: str | None = None


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    brand: str | None = None
    price: float = Field(default=0.0, ge=0)
    unit: str | None = None
    stock_qty: int = Field(default=0, ge=0)
    category: str | None = None
    barcode: str | None = None
    qty_per_pouch: int | None = None
    qty_per_bulk: int | None = None
    legacy_id: int | None = None
    source: str = "manual"


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    brand: str | None = None
    price: float | None = Field(default=None, ge=0)
    unit: str | None = None
    stock_qty: int | None = Field(default=None, ge=0)
    category: str | None = None
    barcode: str | None = None
    qty_per_pouch: int | None = None
    qty_per_bulk: int | None = None
    legacy_id: int | None = None
    source: str | None = None
    is_active: bool | None = None


class ProductResponse(BaseModel):
    id: UUID
    name: str
    brand: str | None
    price: float
    unit: str | None
    stock_qty: int
    category: str | None
    barcode: str | None
    qty_per_pouch: int | None
    qty_per_bulk: int | None
    legacy_id: int | None
    source: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProductList(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
    size: int
