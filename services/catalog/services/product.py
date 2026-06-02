import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from services.catalog.repositories.product import ProductRepository
from services.catalog.schemas.product import (
    ProductCreate,
    ProductList,
    ProductResponse,
    ProductUpdate,
)


class ProductService:
    def __init__(self, repository: ProductRepository):
        self.repository = repository

    async def list_products(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        category: str | None = None,
        source: str | None = None,
    ) -> ProductList:
        items, total = await self.repository.get_all(
            session, skip, limit, category, source
        )
        page = (skip // limit) + 1 if limit > 0 else 1
        return ProductList(
            items=[ProductResponse.model_validate(p) for p in items],
            total=total,
            page=page,
            size=limit,
        )

    async def search_products(
        self,
        session: AsyncSession,
        query: str,
        skip: int = 0,
        limit: int = 100,
    ) -> ProductList:
        items, total = await self.repository.search(
            session, query, skip, limit
        )
        page = (skip // limit) + 1 if limit > 0 else 1
        return ProductList(
            items=[ProductResponse.model_validate(p) for p in items],
            total=total,
            page=page,
            size=limit,
        )

    async def get_product(
        self, session: AsyncSession, id: uuid.UUID
    ) -> ProductResponse:
        product = await self.repository.get_by_id(session, id)
        if not product or not product.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )
        return ProductResponse.model_validate(product)

    async def create_product(
        self, session: AsyncSession, data: ProductCreate
    ) -> ProductResponse:
        product = await self.repository.create(
            session, data.model_dump()
        )
        return ProductResponse.model_validate(product)

    async def update_product(
        self,
        session: AsyncSession,
        id: uuid.UUID,
        data: ProductUpdate,
    ) -> ProductResponse:
        product = await self.repository.get_by_id(session, id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            raise HTTPException(
                status_code=400, detail="No fields to update"
            )
        if not product.is_active and "is_active" not in update_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )
        product = await self.repository.update(
            session, id, update_data
        )
        return ProductResponse.model_validate(product)

    async def delete_product(
        self, session: AsyncSession, id: uuid.UUID
    ) -> bool:
        result = await self.repository.soft_delete(session, id)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )
        return True

    @staticmethod
    def _to_int(val) -> int | None:
        if val is None:
            return None
        try:
            return int(val)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _to_float(val) -> float | None:
        if val is None:
            return None
        try:
            return float(val)
        except (ValueError, TypeError):
            return None

    async def import_from_excel(
        self, session: AsyncSession, rows: list[dict]
    ) -> int:
        count = 0
        for row in rows:
            legacy_id = row.get("ID")
            if legacy_id is not None:
                try:
                    legacy_id = int(legacy_id)
                except (ValueError, TypeError):
                    legacy_id = None
                if legacy_id is not None:
                    existing = await self.repository.get_by_legacy_id(
                        session, legacy_id
                    )
                    if existing:
                        continue

            product_data = {
                "name": str(row.get("PRODUCTO", "")).strip(),
                "brand": (
                    str(row.get("MARCA")).strip()
                    if row.get("MARCA")
                    else None
                ),
                "price": self._to_float(row.get("PRECIO")) or 0.0,
                "unit": (
                    str(row.get("UNIDAD")).strip()
                    if row.get("UNIDAD")
                    else None
                ),
                "stock_qty": self._to_int(row.get("CANTIDAD")) or 0,
                "category": (
                    str(row.get("CATEGORÍA")).strip()
                    if row.get("CATEGORÍA")
                    else None
                ),
                "barcode": (
                    str(row.get("CÓDIGO")).strip()
                    if row.get("CÓDIGO")
                    else None
                ),
                "qty_per_pouch": self._to_int(
                    row.get("CANTIDAD POR BOLSITA")
                ),
                "qty_per_bulk": self._to_int(
                    row.get("CANTIDAD POR BOLSÓN")
                ),
                "legacy_id": legacy_id,
                "source": "excel",
            }
            await self.repository.create(session, product_data)
            count += 1
        return count
