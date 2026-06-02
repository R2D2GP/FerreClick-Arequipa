from datetime import date, datetime
from typing import Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

INCOME_METHODS = [
    "efectivo", "yape_eximp", "bcp_eximp", "yape_fredy",
    "bcp_fredy", "yape_reyna", "yape_andrea",
]

EXPENSE_METHODS = [
    "flete_1", "flete_2", "flete_3", "factura_1", "factura_2",
    "factura_3", "almuerzo", "viaticos", "devolucion",
    "prestamo", "recarga", "deuda_pendiente", "servicio",
]

ALL_METHODS = list(set(INCOME_METHODS + EXPENSE_METHODS))


class PaymentCreate(BaseModel):
    method: str = Field(..., min_length=1, max_length=50)
    amount: float = Field(...)
    sort_index: int = Field(default=0, ge=0, le=2)


class PaymentUpdate(BaseModel):
    method: str | None = None
    amount: float | None = None
    sort_index: int | None = None


class PaymentResponse(BaseModel):
    id: int
    method: str
    amount: float
    sort_index: int

    model_config = ConfigDict(from_attributes=True)


class MovementCreate(BaseModel):
    date: date
    concept: str = Field(..., min_length=1, max_length=200)
    type: str = Field(..., pattern=r"^(income|expense)$")
    payments: list[PaymentCreate] = Field(..., min_length=1, max_length=3)
    client_id: str | None = None


class MovementUpdate(BaseModel):
    date: str | None = None
    concept: str | None = Field(default=None, min_length=1, max_length=200)
    type: str | None = Field(default=None, pattern=r"^(income|expense)$")
    payments: list[PaymentCreate] | None = None
    client_id: str | None = None


class MovementReorder(BaseModel):
    new_order: int = Field(..., ge=0)


class MovementResponse(BaseModel):
    id: UUID
    date: date
    concept: str
    type: str
    total: float
    sort_order: int
    payments: list[PaymentResponse]
    client_id: UUID | None
    created_by: UUID | None
    is_active: bool
    date_group_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MovementList(BaseModel):
    items: list[MovementResponse]
    total: int
    page: int
    size: int


class MovementGroup(BaseModel):
    date: date
    date_group_id: str
    items: list[MovementResponse]


class MovementGroupedList(BaseModel):
    groups: list[MovementGroup]
    total_groups: int
    total_movements: int


class MovementReport(BaseModel):
    date_from: date
    date_to: date
    total_income: float
    total_expense: float
    balance: float
    count: int
    items: list[MovementResponse]
