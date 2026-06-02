import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.pos.models.client import Client


class ClientRepository:
    async def get_by_id(
        self, session: AsyncSession, id: uuid.UUID
    ) -> Client | None:
        return await session.get(Client, id)

    async def get_by_legacy_id(
        self, session: AsyncSession, legacy_id: str
    ) -> Client | None:
        stmt = select(Client).where(Client.legacy_id == legacy_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_document_id(
        self, session: AsyncSession, document_id: str
    ) -> Client | None:
        stmt = select(Client).where(Client.document_id == document_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        query: str | None = None,
    ) -> tuple[list[Client], int]:
        q = select(Client).where(Client.is_active)

        if query:
            pattern = f"%{query}%"
            q = q.where(
                or_(
                    Client.name.ilike(pattern),
                    Client.document_id.ilike(pattern),
                    Client.phone.ilike(pattern),
                )
            )

        count_q = select(func.count()).select_from(q.subquery())
        total_result = await session.execute(count_q)
        total = total_result.scalar_one()

        result = await session.execute(
            q.offset(skip).limit(limit).order_by(Client.name)
        )
        items = list(result.scalars().all())
        return items, total

    async def create(
        self, session: AsyncSession, data: dict
    ) -> Client:
        client = Client(**data)
        session.add(client)
        await session.commit()
        await session.refresh(client)
        return client

    async def update(
        self, session: AsyncSession, id: uuid.UUID, data: dict
    ) -> Client | None:
        client = await self.get_by_id(session, id)
        if not client:
            return None
        for key, value in data.items():
            setattr(client, key, value)
        await session.commit()
        await session.refresh(client)
        return client

    async def soft_delete(
        self, session: AsyncSession, id: uuid.UUID
    ) -> bool:
        client = await self.get_by_id(session, id)
        if not client:
            return False
        client.is_active = False
        await session.commit()
        return True
