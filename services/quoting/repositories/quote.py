import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from services.quoting.models.quote import Quote, QuoteItem


class QuoteRepository:
    async def create(self, session: AsyncSession, data: dict) -> Quote:
        quote = Quote(**{k: v for k, v in data.items() if k != "items"})
        session.add(quote)
        await session.flush()

        items_data = data.get("items", [])
        for idx, item_data in enumerate(items_data):
            item = QuoteItem(
                quote_id=quote.id,
                raw_product=item_data.get("raw_product", ""),
                normalized_name=item_data.get("normalized_name"),
                product_id=item_data.get("product_id"),
                product_name=item_data.get("product_name"),
                requested_qty=item_data.get("requested_qty", 0),
                requested_unit=item_data.get("requested_unit", "UNIDAD"),
                converted_qty=item_data.get("converted_qty", 0),
                converted_unit=item_data.get("converted_unit", "UNIDAD"),
                unit_price=item_data.get("unit_price"),
                total_price=item_data.get("total_price"),
                match_score=item_data.get("match_score"),
                sort_order=item_data.get("sort_order", idx),
            )
            session.add(item)

        await session.commit()
        return await self.get_by_id(session, quote.id)

    async def get_by_id(self, session: AsyncSession, id: uuid.UUID) -> Quote | None:
        stmt = (
            select(Quote)
            .options(selectinload(Quote.items))
            .where(Quote.id == id, Quote.is_active)
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 20,
        type_filter: str | None = None,
    ) -> tuple[list[Quote], int]:
        from sqlalchemy import func as sa_func

        base = select(Quote).where(Quote.is_active)
        if type_filter:
            base = base.where(Quote.type == type_filter)

        count_q = select(sa_func.count()).select_from(base.subquery())
        total_result = await session.execute(count_q)
        total = total_result.scalar()

        q = base.options(selectinload(Quote.items)).order_by(Quote.created_at.desc())
        result = await session.execute(q.offset(skip).limit(limit))
        items = list(result.scalars().all())
        return items, total

    async def delete(self, session: AsyncSession, id: uuid.UUID) -> bool:
        stmt = (
            update(Quote)
            .where(Quote.id == id, Quote.is_active)
            .values(is_active=False)
        )
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0
