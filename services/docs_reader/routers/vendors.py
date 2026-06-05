from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from services.shared.database import get_session
from services.docs_reader.repositories.vendor import VendorRepository
from services.docs_reader.schemas.vendor import VendorCreate, VendorResponse, VendorUpdate

router = APIRouter(prefix="/api/v1/vendors", tags=["vendors"])


def get_vendor_repository() -> VendorRepository:
    return VendorRepository()


@router.get("", response_model=list[VendorResponse])
async def list_vendors(
    session: AsyncSession = Depends(get_session),
    repository: VendorRepository = Depends(get_vendor_repository),
):
    vendors = await repository.get_all(session)
    return [VendorResponse.model_validate(v) for v in vendors]


@router.post("", response_model=VendorResponse, status_code=status.HTTP_201_CREATED)
async def create_vendor(
    data: VendorCreate,
    session: AsyncSession = Depends(get_session),
    repository: VendorRepository = Depends(get_vendor_repository),
):
    existing = await repository.get_by_code(session, data.code)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Vendor code '{data.code}' already exists",
        )
    vendor = await repository.create(session, data.model_dump())
    return VendorResponse.model_validate(vendor)


@router.put("/{code}", response_model=VendorResponse)
async def update_vendor(
    code: str,
    data: VendorUpdate,
    session: AsyncSession = Depends(get_session),
    repository: VendorRepository = Depends(get_vendor_repository),
):
    vendor = await repository.update(session, code, data.model_dump())
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vendor code '{code}' not found",
        )
    return VendorResponse.model_validate(vendor)


@router.delete("/{code}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vendor(
    code: str,
    session: AsyncSession = Depends(get_session),
    repository: VendorRepository = Depends(get_vendor_repository),
):
    deleted = await repository.soft_delete(session, code)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vendor code '{code}' not found",
        )
