import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from services.pos.repositories.client import ClientRepository
from services.pos.schemas.client import (
    ClientCreate,
    ClientList,
    ClientResponse,
    ClientUpdate,
)
from services.pos.services.client import ClientService
from services.shared.database import get_session


class ClientImportRow(BaseModel):
    legacy_id: str | None = Field(None, max_length=50)
    name: str = Field(..., max_length=200)
    address: str | None = Field(None, max_length=300)
    phone: str | None = Field(None, max_length=20)
    document_id: str | None = Field(None, max_length=20)


class ClientImportRequest(BaseModel):
    rows: list[ClientImportRow]


class ClientImportResponse(BaseModel):
    created: int

router = APIRouter(prefix="/api/v1/clients", tags=["clients"])


def get_client_service() -> ClientService:
    return ClientService(ClientRepository())


@router.get("", response_model=ClientList)
async def list_clients(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=0, le=500),
    q: str | None = None,
    session: AsyncSession = Depends(get_session),
    service: ClientService = Depends(get_client_service),
):
    return await service.list_clients(session, skip, limit, q)


@router.get("/{id}", response_model=ClientResponse)
async def get_client(
    id: str,
    session: AsyncSession = Depends(get_session),
    service: ClientService = Depends(get_client_service),
):
    try:
        client_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid client ID")
    return await service.get_client(session, client_id)


@router.post("", response_model=ClientResponse, status_code=201)
async def create_client(
    data: ClientCreate,
    session: AsyncSession = Depends(get_session),
    service: ClientService = Depends(get_client_service),
):
    return await service.create_client(session, data)


@router.put("/{id}", response_model=ClientResponse)
async def update_client(
    id: str,
    data: ClientUpdate,
    session: AsyncSession = Depends(get_session),
    service: ClientService = Depends(get_client_service),
):
    try:
        client_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid client ID")
    return await service.update_client(session, client_id, data)


@router.post("/import", response_model=ClientImportResponse, status_code=201)
async def import_clients(
    data: ClientImportRequest,
    session: AsyncSession = Depends(get_session),
    service: ClientService = Depends(get_client_service),
):
    created = await service.import_from_excel(
        session, [r.model_dump() for r in data.rows]
    )
    return ClientImportResponse(created=created)


@router.delete("/{id}", status_code=204)
async def delete_client(
    id: str,
    session: AsyncSession = Depends(get_session),
    service: ClientService = Depends(get_client_service),
):
    try:
        client_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid client ID")
    await service.delete_client(session, client_id)
