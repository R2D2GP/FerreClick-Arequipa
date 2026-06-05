import os
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from services.shared.database import get_session
from services.docs_reader.repositories.document import DocumentRepository
from services.docs_reader.repositories.vendor import VendorRepository
from services.docs_reader.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
    ProcessResponse,
)
from services.docs_reader.services.exporter import DocsExporter
from services.docs_reader.services.extractor import PDFExtractor

router = APIRouter(prefix="/api/v1/docs", tags=["docs"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


def get_document_repository() -> DocumentRepository:
    return DocumentRepository()


def get_extractor() -> PDFExtractor:
    return PDFExtractor()


def get_exporter() -> DocsExporter:
    return DocsExporter()


def get_vendor_repository() -> VendorRepository:
    return VendorRepository()


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    original_filename: str = Form(""),
    session: AsyncSession = Depends(get_session),
    repository: DocumentRepository = Depends(get_document_repository),
    extractor: PDFExtractor = Depends(get_extractor),
    vendor_repo: VendorRepository = Depends(get_vendor_repository),
):
    """Upload a PDF document, extract its contents, and store in the database.

    Only PDF files are accepted. The file is saved locally in the uploads/
    directory and processed immediately for text extraction.
    """
    # Validate file extension
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid file type '{ext}'. Only PDF files are allowed.",
        )

    # Ignore original filename — use UUID to prevent path traversal
    safe_filename = f"document_{uuid.uuid4().hex}.pdf"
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

    # Load vendor mappings and run extractor
    vendor_map = await vendor_repo.get_active_map(session)
    extracted = extractor.process_document(str(filepath), vendor_map)

    # Build document data — saved as "pending" so /process can run
    # duplicate detection and validate extraction quality
    doc_data = {
        "filename": safe_filename,
        "original_filename": original_filename or file.filename or "",
        "filepath": str(filepath),
        "extracted_text": extracted["extracted_text"],
        "vendor": extracted["vendor"],
        "client_name": extracted["client_name"],
        "total": extracted["total"],
        "date": extracted["date"],
        "address": extracted["address"],
        "zone": extracted["zone"],
        "note_number": extracted["note_number"],
        "status": "pending",
    }

    document = await repository.create(session, doc_data)
    return DocumentUploadResponse(
        id=document.id,
        filename=document.filename,
        original_filename=document.original_filename or "",
        status=document.status,
    )


@router.post("/process", response_model=ProcessResponse)
async def process_documents(
    session: AsyncSession = Depends(get_session),
    repository: DocumentRepository = Depends(get_document_repository),
    extractor: PDFExtractor = Depends(get_extractor),
    vendor_repo: VendorRepository = Depends(get_vendor_repository),
):
    """Re-process all pending documents. Detects duplicates by matching
    note_number and vendor across existing processed documents.
    """
    vendor_map = await vendor_repo.get_active_map(session)
    pending = await repository.get_pending(session)
    processed_count = 0
    duplicate_count = 0

    for doc in pending:
        # Re-run extraction if needed (upload may have saved empty text)
        if not doc.extracted_text:
            try:
                extracted = extractor.process_document(doc.filepath, vendor_map)
                doc.extracted_text = extracted["extracted_text"]
                doc.vendor = extracted["vendor"]
                doc.client_name = extracted["client_name"]
                doc.total = extracted["total"]
                doc.date = extracted["date"]
                doc.address = extracted["address"]
                doc.zone = extracted["zone"]
                doc.note_number = extracted["note_number"]
            except Exception:
                doc.status = "error"
                await session.commit()
                continue

        # If PDF has no extractable text (scanned / image-only), flag as error
        if not doc.extracted_text:
            doc.status = "error"
            await session.commit()
            continue

        # Every processed note must have a number
        if not doc.note_number:
            doc.status = "error"
            await session.commit()
            continue

        # Duplicate detection: same note_number + vendor already exists
        if doc.note_number and doc.vendor:
            all_docs = await repository.get_all_processed(session)
            for existing in all_docs:
                if (
                    existing.id != doc.id
                    and existing.note_number == doc.note_number
                    and existing.vendor == doc.vendor
                ):
                    doc.is_duplicate = True
                    doc.status = "duplicate"
                    duplicate_count += 1
                    break

        if doc.status == "pending":
            doc.status = "processed"
            processed_count += 1

    await session.commit()

    return ProcessResponse(
        message=f"Processed {processed_count} documents "
        f"({duplicate_count} duplicates found)",
        processed_count=processed_count,
        duplicate_count=duplicate_count,
        export_url="/api/v1/docs/export",
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
    repository: DocumentRepository = Depends(get_document_repository),
):
    """List all active documents with pagination.

    Returns documents ordered by note number.
    Includes detected gaps in consecutive note sequences.
    """
    items, total = await repository.get_all(session, skip, limit)
    page = (skip // limit) + 1 if limit > 0 else 1

    all_active, _ = await repository.get_all(session, 0, 0)
    missing = DocumentRepository.find_missing_notes(all_active)

    validated = []
    for d in items:
        v = DocumentResponse.model_validate(d)
        if not v.zone and v.address:
            v.zone = v.address
        validated.append(v)
    return DocumentListResponse(
        items=validated,
        total=total,
        page=page,
        size=limit,
        missing=missing,
    )


@router.get("/export")
async def export_documents(
    session: AsyncSession = Depends(get_session),
    repository: DocumentRepository = Depends(get_document_repository),
    exporter: DocsExporter = Depends(get_exporter),
):
    """Export all processed documents to an Excel file.

    Returns the Excel file as a download with columns:
    Nota N°, Vendedor, Cliente, Total, Mes, Zona.
    Includes blank rows for missing note numbers.
    """
    documents = await repository.get_all_processed(session)
    doc_dicts: list[dict] = [
        {
            "note_number": d.note_number,
            "vendor": d.vendor,
            "client_name": d.client_name,
            "total": d.total,
            "date": d.date,
            "zone": d.zone or d.address,
        }
        for d in documents
    ]

    # ── Helper for ordered merge by (number, full_string) ──
    def _merge_key(s: str) -> tuple:
        m = re.match(r"(\d+)", s)
        return (int(m.group(1)), s) if m else (10**12, s)

    missing = DocumentRepository.find_missing_notes(documents)
    if missing:
        missing.sort(key=_merge_key)
        m_iter = iter(missing)
        next_m = next(m_iter, None)
        merged: list[dict] = []
        for doc_dict in doc_dicts:
            raw = doc_dict["note_number"] or ""
            while next_m is not None and _merge_key(next_m) < _merge_key(raw):
                merged.append({
                    "note_number": next_m,
                    "vendor": "", "client_name": "", "total": None, "date": None, "zone": "",
                })
                next_m = next(m_iter, None)
            merged.append(doc_dict)
        while next_m is not None:
            merged.append({
                "note_number": next_m,
                "vendor": "", "client_name": "", "total": None, "date": None, "zone": "",
            })
            next_m = next(m_iter, None)
        doc_dicts = merged

    excel_bytes = exporter.export_to_excel(doc_dicts)

    # Write to a temp file for FileResponse
    export_path = UPLOAD_DIR / "export_documentos.xlsx"
    export_path.write_bytes(excel_bytes)

    return FileResponse(
        path=str(export_path),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="documentos_export.xlsx",
    )


@router.post("/clear")
async def clear_all_documents(
    confirm: bool = Query(False),
    session: AsyncSession = Depends(get_session),
    repository: DocumentRepository = Depends(get_document_repository),
):
    """Delete all active documents: remove DB records and physical PDFs."""
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation required: set ?confirm=true to proceed",
        )
    docs = await repository.get_all_active(session)

    for doc in docs:
        try:
            if doc.filepath and os.path.exists(doc.filepath):
                os.remove(doc.filepath)
        except OSError:
            pass

    deleted_count = await repository.hard_delete_all(session)
    return {"message": f"Se eliminaron {deleted_count} documento(s) y sus archivos PDF"}


@router.get("/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: str,
    session: AsyncSession = Depends(get_session),
    repository: DocumentRepository = Depends(get_document_repository),
):
    """Get a single document by its UUID with full extracted data."""
    try:
        document_id = uuid.UUID(doc_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid document ID",
        )

    document = await repository.get_by_id(session, document_id)
    if not document or not document.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    result = DocumentResponse.model_validate(document)
    if not result.zone and result.address:
        result.zone = result.address
    return result


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    doc_id: str,
    session: AsyncSession = Depends(get_session),
    repository: DocumentRepository = Depends(get_document_repository),
):
    """Soft-delete a document (sets is_active=False)."""
    try:
        document_id = uuid.UUID(doc_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid document ID",
        )

    result = await repository.soft_delete(session, document_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
