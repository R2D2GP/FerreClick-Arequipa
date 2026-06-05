import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from services.shared.database import get_session
from services.docs_barcode.repositories.invoice import InvoiceRepository
from services.docs_barcode.schemas.invoice import (
    ExtractedItem,
    InvoiceListResponse,
    InvoiceResponse,
    InvoiceUploadResponse,
    ProcessResponse,
)
from services.docs_barcode.services.exporter import BarcodeExporter
from services.docs_barcode.services.extractor import InvoiceExtractor
from services.docs_barcode.services.matcher import BarcodeMatcher

router = APIRouter(prefix="/api/v1/barcode", tags=["barcode"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


def get_invoice_repository() -> InvoiceRepository:
    return InvoiceRepository()


def get_extractor() -> InvoiceExtractor:
    return InvoiceExtractor()


def get_exporter() -> BarcodeExporter:
    return BarcodeExporter()


async def get_product_provider() -> list[dict]:
    """Fetch all active products from the Catalog service for matching.

    Uses importlib to handle the cross-service import since catalog
    is a separate microservice package.
    """
    import importlib

    try:
        cat_mod = importlib.import_module("services.catalog.repositories.product")
        product_repo_cls = cat_mod.ProductRepository
        db_mod = importlib.import_module("services.shared.database")
        get_session_fn = db_mod.get_session

        repo = product_repo_cls()
        async for session in get_session_fn():
            products, _ = await repo.get_all(session, limit=10000)
            return [
                {
                    "id": str(p.id),
                    "name": p.name.upper(),
                    "price": float(p.price) if p.price else 0.0,
                    "barcode": p.barcode or "",
                }
                for p in products
                if p.is_active
            ]
    except (ImportError, Exception):
        # If catalog service is not available, return empty list
        # so matching will mark everything for review
        return []


@router.post(
    "/upload",
    response_model=InvoiceUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_invoice(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
    repository: InvoiceRepository = Depends(get_invoice_repository),
    extractor: InvoiceExtractor = Depends(get_extractor),
):
    """Upload an invoice PDF, extract product lines, and return the results.

    Only PDF files are accepted. The file is saved locally and processed
    immediately for product line extraction.
    """
    # Validate file extension
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid file type '{ext}'. Only PDF files are allowed.",
        )

    # Ignore original filename — use UUID to prevent path traversal
    safe_filename = f"invoice_{uuid.uuid4().hex}.pdf"
    filepath = UPLOAD_DIR / safe_filename

    # Read content before saving for validation
    content = await file.read()

    # Validate file size
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 50 MB)")

    # Validate PDF magic bytes
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=422, detail="File is not a valid PDF")

    filepath.write_bytes(content)

    # Run extractor
    try:
        extracted_items = extractor.process_invoice(str(filepath))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to extract data from PDF: {e}",
        )

    # Build invoice data
    invoice_data = {
        "filename": safe_filename,
        "filepath": str(filepath),
        "extracted_items": extracted_items,
        "status": "pending",
    }

    invoice = await repository.create(session, invoice_data)
    items = [ExtractedItem(**item) for item in (extracted_items or [])]

    return InvoiceUploadResponse(
        id=invoice.id,
        filename=invoice.filename,
        status=invoice.status,
        items=items,
    )


@router.post("/process/{invoice_id}", response_model=ProcessResponse)
async def process_invoice(
    invoice_id: str,
    session: AsyncSession = Depends(get_session),
    repository: InvoiceRepository = Depends(get_invoice_repository),
    products: list[dict] = Depends(get_product_provider),
):
    """Match a single invoice's items against the catalog.

    Each product line is fuzzy-matched against the catalog. Items with
    a match score below 80 are flagged as needs_review.
    """
    try:
        inv_id = uuid.UUID(invoice_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid invoice ID",
        )

    invoice = await repository.get_by_id(session, inv_id)
    if not invoice or not invoice.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )

    if not invoice.extracted_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invoice has no extracted items to process",
        )

    matcher = BarcodeMatcher(products)
    matched_items = matcher.batch_match(invoice.extracted_items)

    reviewed_count = sum(1 for item in matched_items if item.get("needs_review"))

    updated = await repository.update(
        session,
        inv_id,
        {
            "extracted_items": matched_items,
            "status": "processed",
        },
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )

    return ProcessResponse(
        message=f"Processed {len(matched_items)} items "
        f"({reviewed_count} need review)",
        processed_count=len(matched_items),
        reviewed_count=reviewed_count,
    )


@router.post("/process-all", response_model=ProcessResponse)
async def process_all_invoices(
    session: AsyncSession = Depends(get_session),
    repository: InvoiceRepository = Depends(get_invoice_repository),
    products: list[dict] = Depends(get_product_provider),
):
    """Process all pending invoices, matching items against the catalog.

    Iterates through all invoices with status 'pending' and runs the
    fuzzy matching pipeline on each.
    """
    all_invoices, _ = await repository.get_all(session, limit=10000)
    pending = [inv for inv in all_invoices if inv.status == "pending"]

    if not pending:
        return ProcessResponse(
            message="No pending invoices to process",
            processed_count=0,
            reviewed_count=0,
        )

    matcher = BarcodeMatcher(products)
    total_processed = 0
    total_reviewed = 0

    for inv in pending:
        if not inv.extracted_items:
            continue
        matched_items = matcher.batch_match(inv.extracted_items)
        reviewed = sum(1 for item in matched_items if item.get("needs_review"))
        total_reviewed += reviewed
        total_processed += len(matched_items)

        inv.extracted_items = matched_items
        inv.status = "processed"

    await session.commit()

    return ProcessResponse(
        message=f"Processed {total_processed} items across "
        f"{len(pending)} invoices ({total_reviewed} need review)",
        processed_count=total_processed,
        reviewed_count=total_reviewed,
    )


@router.get("", response_model=InvoiceListResponse)
async def list_invoices(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
    repository: InvoiceRepository = Depends(get_invoice_repository),
):
    """List all invoices with pagination.

    Returns invoices ordered by creation date (newest first).
    """
    items, total = await repository.get_all(session, skip, limit)
    page = (skip // limit) + 1 if limit > 0 else 1
    return InvoiceListResponse(
        items=[
            InvoiceResponse(
                id=inv.id,
                filename=inv.filename,
                status=inv.status,
                items=[ExtractedItem(**item) for item in (inv.extracted_items or [])],
                created_at=inv.created_at,
            )
            for inv in items
        ],
        total=total,
        page=page,
        size=limit,
    )


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: str,
    session: AsyncSession = Depends(get_session),
    repository: InvoiceRepository = Depends(get_invoice_repository),
):
    """Get a single invoice by its UUID with full extracted items."""
    try:
        inv_id = uuid.UUID(invoice_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid invoice ID",
        )

    invoice = await repository.get_by_id(session, inv_id)
    if not invoice or not invoice.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )

    return InvoiceResponse(
        id=invoice.id,
        filename=invoice.filename,
        status=invoice.status,
        items=[ExtractedItem(**item) for item in (invoice.extracted_items or [])],
        created_at=invoice.created_at,
    )


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_invoice(
    invoice_id: str,
    session: AsyncSession = Depends(get_session),
    repository: InvoiceRepository = Depends(get_invoice_repository),
):
    """Soft-delete an invoice (sets is_active=False)."""
    try:
        inv_id = uuid.UUID(invoice_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid invoice ID",
        )

    result = await repository.delete(session, inv_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )


@router.post("/export/{invoice_id}")
async def export_invoice(
    invoice_id: str,
    session: AsyncSession = Depends(get_session),
    repository: InvoiceRepository = Depends(get_invoice_repository),
    exporter: BarcodeExporter = Depends(get_exporter),
):
    """Export a single invoice's items to an Excel file.

    Returns the Excel file as a download with columns:
    Cantidad, Producto, Precio, Match, Código Barra, Revisar.
    """
    try:
        inv_id = uuid.UUID(invoice_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid invoice ID",
        )

    invoice = await repository.get_by_id(session, inv_id)
    if not invoice or not invoice.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )

    items = invoice.extracted_items or []
    excel_bytes = exporter.export_to_excel(items)

    export_path = UPLOAD_DIR / f"export_{invoice_id}.xlsx"
    export_path.write_bytes(excel_bytes)

    # Clean up: delete DB record + uploaded PDF
    pdf_path = Path(invoice.filepath)
    await repository.hard_delete(session, inv_id)
    if pdf_path.exists():
        pdf_path.unlink()

    return FileResponse(
        path=str(export_path),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=f"{invoice.filename.rsplit('.', 1)[0]}_barcode.xlsx",
    )


@router.post("/export-all")
async def export_all_invoices(
    session: AsyncSession = Depends(get_session),
    repository: InvoiceRepository = Depends(get_invoice_repository),
    exporter: BarcodeExporter = Depends(get_exporter),
):
    """Export all processed invoices to a single Excel file.

    Returns the Excel file as a download with all items across all
    processed invoices.
    """
    all_invoices, _ = await repository.get_all(session, limit=10000)
    processed = [inv for inv in all_invoices if inv.status == "processed"]

    all_items: list[dict] = []
    for inv in processed:
        items = inv.extracted_items or []
        for item in items:
            all_items.append({**item, "_invoice": inv.filename})

    if not all_items:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No processed invoices to export",
        )

    excel_bytes = exporter.export_to_excel(all_items)

    export_path = UPLOAD_DIR / f"export_all_{uuid.uuid4().hex}.xlsx"
    export_path.write_bytes(excel_bytes)

    # Clean up: delete all processed DB records + uploaded PDFs
    for inv in processed:
        pdf_path = Path(inv.filepath)
        if pdf_path.exists():
            pdf_path.unlink()
    await repository.hard_delete_processed(session)

    return FileResponse(
        path=str(export_path),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="all_barcodes.xlsx",
    )
