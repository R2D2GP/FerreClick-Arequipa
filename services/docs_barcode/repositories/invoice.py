import uuid

from sqlalchemy import delete as sa_delete
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.docs_barcode.models.invoice import Invoice


class InvoiceRepository:
    """Data access layer for Invoice entities."""

    async def create(
        self, session: AsyncSession, data: dict
    ) -> Invoice:
        """Create a new invoice record."""
        invoice = Invoice(**data)
        session.add(invoice)
        await session.commit()
        await session.refresh(invoice)
        return invoice

    async def get_by_id(
        self, session: AsyncSession, inv_id: uuid.UUID
    ) -> Invoice | None:
        """Get a single invoice by its UUID."""
        return await session.get(Invoice, inv_id)

    async def get_all(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Invoice], int]:
        """Get paginated list of active invoices with total count."""
        query = select(Invoice).where(Invoice.is_active)

        count_q = select(func.count()).select_from(query.subquery())
        total_result = await session.execute(count_q)
        total = total_result.scalar_one()

        result = await session.execute(
            query.offset(skip).limit(limit).order_by(Invoice.created_at.desc())
        )
        items = list(result.scalars().all())

        return items, total

    async def update(
        self, session: AsyncSession, inv_id: uuid.UUID, data: dict
    ) -> Invoice | None:
        """Update an existing invoice's fields."""
        invoice = await self.get_by_id(session, inv_id)
        if not invoice:
            return None
        for key, value in data.items():
            setattr(invoice, key, value)
        await session.commit()
        await session.refresh(invoice)
        return invoice

    async def delete(
        self, session: AsyncSession, inv_id: uuid.UUID
    ) -> bool:
        """Soft-delete an invoice (set is_active=False)."""
        invoice = await self.get_by_id(session, inv_id)
        if not invoice:
            return False
        invoice.is_active = False
        await session.commit()
        return True

    async def hard_delete(
        self, session: AsyncSession, inv_id: uuid.UUID
    ) -> bool:
        """Permanently delete an invoice from the database."""
        invoice = await self.get_by_id(session, inv_id)
        if not invoice:
            return False
        await session.delete(invoice)
        await session.commit()
        return True

    async def hard_delete_processed(
        self, session: AsyncSession
    ) -> int:
        """Permanently delete all processed invoices.

        Returns the number of deleted rows.
        """
        result = await session.execute(
            sa_delete(Invoice).where(Invoice.status == "processed")
        )
        await session.commit()
        return result.rowcount
