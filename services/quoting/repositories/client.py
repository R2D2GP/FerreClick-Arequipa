from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class ClientRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def search_by_name(self, name: str) -> dict | None:
        stmt = text(
            "SELECT id, name, phone, address, document_id "
            "FROM clients "
            "WHERE LOWER(name) LIKE LOWER(:name) "
            "LIMIT 1"
        )
        result = await self.session.execute(stmt, {"name": f"%{name}%"})
        row = result.fetchone()
        if row is None:
            return None
        return {
            "id": str(row[0]),
            "name": row[1],
            "phone": row[2],
            "address": row[3],
            "document_id": row[4],
        }

    async def get_by_id(self, client_id: str) -> dict | None:
        from uuid import UUID
        try:
            uid = UUID(client_id)
        except ValueError:
            return None
        stmt = text(
            "SELECT id, name, phone, address, document_id "
            "FROM clients WHERE id = :id"
        )
        result = await self.session.execute(stmt, {"id": uid})
        row = result.fetchone()
        if row is None:
            return None
        return {
            "id": str(row[0]),
            "name": row[1],
            "phone": row[2],
            "address": row[3],
            "document_id": row[4],
        }
