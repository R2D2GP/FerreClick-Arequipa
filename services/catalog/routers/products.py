import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from services.catalog.repositories.product import ProductRepository
from services.catalog.schemas.product import (
    ProductCreate,
    ProductImportRow,
    ProductList,
    ProductResponse,
    ProductUpdate,
)
from services.catalog.services.product import ProductService
from services.shared.database import get_session

router = APIRouter(prefix="/api/v1/products", tags=["products"])


def get_product_service() -> ProductService:
    return ProductService(ProductRepository())


@router.get("/search", response_model=ProductList)
async def search_products(
    q: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
    service: ProductService = Depends(get_product_service),
):
    """Search products by name (case-insensitive partial match)."""
    return await service.search_products(session, q, skip, limit)


@router.get("", response_model=ProductList)
async def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    category: str | None = None,
    source: str | None = None,
    session: AsyncSession = Depends(get_session),
    service: ProductService = Depends(get_product_service),
):
    """List active products with optional filtering by category and source."""
    return await service.list_products(
        session, skip, limit, category, source
    )


@router.get("/{id}", response_model=ProductResponse)
async def get_product(
    id: str,
    session: AsyncSession = Depends(get_session),
    service: ProductService = Depends(get_product_service),
):
    """Get a single product by its UUID."""
    try:
        product_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid product ID",
        )
    return await service.get_product(session, product_id)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    session: AsyncSession = Depends(get_session),
    service: ProductService = Depends(get_product_service),
):
    """Create a new product."""
    return await service.create_product(session, data)


@router.post("/import", status_code=status.HTTP_201_CREATED)
async def import_products(
    rows: list[ProductImportRow],
    session: AsyncSession = Depends(get_session),
    service: ProductService = Depends(get_product_service),
):
    """Import products from Excel data rows. Skips duplicates based on legacy_id."""
    dict_rows = [row.model_dump(by_alias=True) for row in rows]
    count = await service.import_from_excel(session, dict_rows)
    return {"imported": count}


@router.put("/{id}", response_model=ProductResponse)
async def update_product(
    id: str,
    data: ProductUpdate,
    session: AsyncSession = Depends(get_session),
    service: ProductService = Depends(get_product_service),
):
    """Update an existing product. Only provided fields are updated."""
    try:
        product_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid product ID",
        )
    return await service.update_product(session, product_id, data)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    id: str,
    session: AsyncSession = Depends(get_session),
    service: ProductService = Depends(get_product_service),
):
    """Soft-delete a product (sets is_active=False)."""
    try:
        product_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid product ID",
        )
    await service.delete_product(session, product_id)
