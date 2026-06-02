import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from services.pos.repositories.client import ClientRepository
from services.pos.schemas.client import (
    ClientCreate,
    ClientList,
    ClientResponse,
    ClientUpdate,
)


class ClientService:
    def __init__(self, repository: ClientRepository):
        self.repository = repository

    async def list_clients(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        query: str | None = None,
    ) -> ClientList:
        items, total = await self.repository.get_all(
            session, skip, limit, query
        )
        page = (skip // limit) + 1 if limit > 0 else 1
        return ClientList(
            items=[ClientResponse.model_validate(c) for c in items],
            total=total,
            page=page,
            size=limit,
        )

    async def get_client(
        self, session: AsyncSession, id: uuid.UUID
    ) -> ClientResponse:
        client = await self.repository.get_by_id(session, id)
        if not client or not client.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client not found",
            )
        return ClientResponse.model_validate(client)

    async def create_client(
        self, session: AsyncSession, data: ClientCreate
    ) -> ClientResponse:
        if data.document_id:
            existing = await self.repository.get_by_document_id(
                session, data.document_id
            )
            if existing:
                raise HTTPException(
                    status_code=400,
                    detail="Ya existe un cliente con ese documento",
                )
        client = await self.repository.create(
            session, data.model_dump()
        )
        return ClientResponse.model_validate(client)

    async def update_client(
        self,
        session: AsyncSession,
        id: uuid.UUID,
        data: ClientUpdate,
    ) -> ClientResponse:
        client = await self.repository.get_by_id(session, id)
        if not client or not client.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client not found",
            )
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            raise HTTPException(
                status_code=400, detail="No fields to update"
            )
        if "document_id" in update_data and update_data["document_id"]:
            existing = await self.repository.get_by_document_id(
                session, update_data["document_id"]
            )
            if existing and existing.id != id:
                raise HTTPException(
                    status_code=400,
                    detail="Ya existe un cliente con ese documento",
                )
        updated = await self.repository.update(session, id, update_data)
        return ClientResponse.model_validate(updated)

    async def import_from_excel(
        self, session: AsyncSession, rows: list[dict]
    ) -> int:
        created = 0
        for row in rows:
            legacy_id = row.get("legacy_id")
            if legacy_id:
                existing = await self.repository.get_by_legacy_id(session, legacy_id)
                if existing:
                    continue
            phone = row.get("phone")
            if phone and phone.strip() == "-------":
                phone = None
            document_id = row.get("document_id")
            if document_id and document_id.strip() == "-------":
                document_id = None
            data = {
                "name": row["name"],
                "address": row.get("address"),
                "phone": phone,
                "document_id": document_id,
                "legacy_id": legacy_id,
            }
            await self.repository.create(session, data)
            created += 1
        return created

    async def delete_client(
        self, session: AsyncSession, id: uuid.UUID
    ) -> bool:
        result = await self.repository.soft_delete(session, id)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client not found",
            )
        return True
