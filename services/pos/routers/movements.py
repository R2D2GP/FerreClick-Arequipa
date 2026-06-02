import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from services.pos.repositories.movement import MovementRepository
from services.pos.schemas.movement import (
    MovementCreate,
    MovementGroupedList,
    MovementList,
    MovementReorder,
    MovementReport,
    MovementResponse,
    MovementUpdate,
)
from services.pos.services.movement import MovementService
from services.pos.services.pdf_report import generate_report_pdf
from services.shared.database import get_session

router = APIRouter(prefix="/api/v1/movements", tags=["movements"])


def get_movement_service() -> MovementService:
    return MovementService(MovementRepository())


@router.get("", response_model=MovementList)
async def list_movements(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=0, le=500),
    date_from: str | None = None,
    date_to: str | None = None,
    type: str | None = None,
    q: str | None = None,
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    from datetime import date

    d_from = date.fromisoformat(date_from) if date_from else None
    d_to = date.fromisoformat(date_to) if date_to else None
    return await service.list_movements(
        session, skip, limit, d_from, d_to, type, q
    )


@router.get("/grouped", response_model=MovementGroupedList)
async def get_grouped_movements(
    date_from: str | None = None,
    date_to: str | None = None,
    type: str | None = None,
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    from datetime import date

    d_from = date.fromisoformat(date_from) if date_from else None
    d_to = date.fromisoformat(date_to) if date_to else None
    return await service.get_grouped(session, d_from, d_to, type)


@router.get("/report", response_model=MovementReport)
async def get_movement_report(
    date_from: str = Query(...),
    date_to: str = Query(...),
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    from datetime import date

    d_from = date.fromisoformat(date_from)
    d_to = date.fromisoformat(date_to)
    return await service.get_report(session, d_from, d_to)


@router.get("/report/pdf")
async def export_report_pdf(
    date_from: str = Query(...),
    date_to: str = Query(...),
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    from datetime import date

    d_from = date.fromisoformat(date_from)
    d_to = date.fromisoformat(date_to)
    report = await service.get_report(session, d_from, d_to)
    items = [m.model_dump() for m in report.items]
    pdf_bytes = generate_report_pdf(d_from, d_to, items)
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=planilla_{date_from}_a_{date_to}.pdf"
        },
    )


@router.get("/{id}", response_model=MovementResponse)
async def get_movement(
    id: str,
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    try:
        movement_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid movement ID")
    return await service.get_movement(session, movement_id)


@router.post("", response_model=MovementResponse, status_code=201)
async def create_movement(
    data: MovementCreate,
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    return await service.create_movement(session, data)


@router.put("/{id}", response_model=MovementResponse)
async def update_movement(
    id: str,
    data: MovementUpdate,
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    try:
        movement_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid movement ID")
    return await service.update_movement(session, movement_id, data)


@router.delete("/{id}", status_code=204)
async def delete_movement(
    id: str,
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    try:
        movement_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid movement ID")
    await service.delete_movement(session, movement_id)


@router.delete("/date/{date_group_id}", status_code=200)
async def delete_date_group(
    date_group_id: str,
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    count = await service.delete_date_group(session, date_group_id)
    return {"deleted": count}


@router.put("/{id}/reorder", response_model=MovementResponse)
async def reorder_movement(
    id: str,
    data: MovementReorder,
    session: AsyncSession = Depends(get_session),
    service: MovementService = Depends(get_movement_service),
):
    try:
        movement_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid movement ID")
    return await service.reorder_movement(session, movement_id, data)
