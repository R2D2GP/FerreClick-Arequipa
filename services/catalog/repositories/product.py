import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.catalog.models.product import Product


class ProductRepository:
    async def get_by_id(self, session: AsyncSession, id: uuid.UUID) -> Product | None:
        return await session.get(Product, id)

    async def get_by_legacy_id(
        self, session: AsyncSession, legacy_id: int
    ) -> Product | None:
        stmt = select(Product).where(Product.legacy_id == legacy_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_barcode(
        self, session: AsyncSession, barcode: str
    ) -> Product | None:
        stmt = select(Product).where(Product.barcode == barcode)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        category: str | None = None,
        source: str | None = None,
    ) -> tuple[list[Product], int]:
        query = select(Product).where(Product.is_active)

        if category:
            query = query.where(Product.category == category)
        if source:
            query = query.where(Product.source == source)

        count_q = select(func.count()).select_from(query.subquery())
        total_result = await session.execute(count_q)
        total = total_result.scalar_one()

        result = await session.execute(
            query.offset(skip).limit(limit).order_by(Product.name)
        )
        items = list(result.scalars().all())

        return items, total

    async def search(
        self,
        session: AsyncSession,
        query_str: str,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Product], int]:
        pattern = f"%{query_str}%"
        query = select(Product).where(
            Product.is_active, Product.name.ilike(pattern)
        )

        count_q = select(func.count()).select_from(query.subquery())
        total_result = await session.execute(count_q)
        total = total_result.scalar_one()

        result = await session.execute(
            query.offset(skip).limit(limit).order_by(Product.name)
        )
        items = list(result.scalars().all())

        return items, total

    async def create(
        self, session: AsyncSession, data: dict
    ) -> Product:
        product = Product(**data)
        session.add(product)
        await session.commit()
        await session.refresh(product)
        return product

    async def update(
        self, session: AsyncSession, id: uuid.UUID, data: dict
    ) -> Product | None:
        product = await self.get_by_id(session, id)
        if not product:
            return None
        for key, value in data.items():
            setattr(product, key, value)
        await session.commit()
        await session.refresh(product)
        return product

    async def soft_delete(
        self, session: AsyncSession, id: uuid.UUID
    ) -> bool:
        product = await self.get_by_id(session, id)
        if not product:
            return False
        product.is_active = False
        await session.commit()
        return True

    async def bulk_create(
        self, session: AsyncSession, items: list[dict]
    ) -> list[Product]:
        products = [Product(**item) for item in items]
        session.add_all(products)
        await session.commit()
        for p in products:
            await session.refresh(p)
        return products
