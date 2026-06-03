import uuid

import pytest


@pytest.mark.asyncio
async def test_health(client):
    """GET /health returns 200."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_ready(client):
    """GET /ready returns 200."""
    response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


@pytest.mark.asyncio
async def test_upload_no_file(client):
    """POST /upload with no file returns 422."""
    response = await client.post("/api/v1/barcode/upload")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_upload_invalid_extension(client):
    """POST /upload with non-PDF file returns 422."""
    response = await client.post(
        "/api/v1/barcode/upload",
        files={"file": ("test.txt", b"not a pdf", "text/plain")},
    )
    assert response.status_code == 422
    data = response.json()
    assert "Invalid file type" in data["detail"]


@pytest.mark.asyncio
async def test_list_empty(client):
    """GET / returns empty list when no invoices exist."""
    response = await client.get("/api/v1/barcode")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


@pytest.mark.asyncio
async def test_get_invoice_not_found(client):
    """GET /{nonexistent} returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.get(f"/api/v1/barcode/{fake_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_process_not_found(client):
    """POST /process/{nonexistent} returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.post(f"/api/v1/barcode/process/{fake_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_not_found(client):
    """DELETE /{nonexistent} returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.delete(f"/api/v1/barcode/{fake_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_invoice_invalid_uuid(client):
    """GET with invalid UUID returns 404."""
    response = await client.get("/api/v1/barcode/not-a-uuid")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_invoice_invalid_uuid(client):
    """DELETE with invalid UUID returns 404."""
    response = await client.delete("/api/v1/barcode/not-a-uuid")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_process_invoice_invalid_uuid(client):
    """POST /process with invalid UUID returns 404."""
    response = await client.post("/api/v1/barcode/process/not-a-uuid")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_export_not_found(client):
    """POST /export/{nonexistent} returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.post(f"/api/v1/barcode/export/{fake_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_export_invoice_invalid_uuid(client):
    """POST /export with invalid UUID returns 404."""
    response = await client.post("/api/v1/barcode/export/not-a-uuid")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_upload_pdf_mock(client):
    """POST /upload with a valid PDF-like file (may fail extraction but should
    still create the invoice record)."""
    # A minimal valid PDF (empty but well-formed)
    minimal_pdf = (
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
        b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj "
        b"xref\n0 3\n0000000000 65535 f \n0000000009 00000 n \n"
        b"0000000058 00000 n \ntrailer<</Size 3/Root 1 0 R>>\nstartxref\n118\n%%EOF"
    )
    response = await client.post(
        "/api/v1/barcode/upload",
        files={"file": ("invoice.pdf", minimal_pdf, "application/pdf")},
    )
    # Should create the record even if extraction yields no items
    assert response.status_code == 201
    data = response.json()
    assert data["filename"].startswith("invoice_")
    assert data["filename"].endswith(".pdf")
    assert data["status"] == "pending"
    assert "id" in data


@pytest.mark.asyncio
async def test_upload_then_get(client):
    """Upload a PDF then retrieve it by ID."""
    minimal_pdf = (
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
        b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj "
        b"xref\n0 3\n0000000000 65535 f \n0000000009 00000 n \n"
        b"0000000058 00000 n \ntrailer<</Size 3/Root 1 0 R>>\nstartxref\n118\n%%EOF"
    )
    upload_resp = await client.post(
        "/api/v1/barcode/upload",
        files={"file": ("test_invoice.pdf", minimal_pdf, "application/pdf")},
    )
    assert upload_resp.status_code == 201
    inv_id = upload_resp.json()["id"]

    get_resp = await client.get(f"/api/v1/barcode/{inv_id}")
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert data["id"] == inv_id
    assert data["filename"].startswith("invoice_")
    assert data["filename"].endswith(".pdf")
    assert data["status"] == "pending"


@pytest.mark.asyncio
async def test_upload_then_soft_delete(client):
    """Upload a PDF, delete it, then verify it's gone."""
    minimal_pdf = (
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
        b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj "
        b"xref\n0 3\n0000000000 65535 f \n0000000009 00000 n \n"
        b"0000000058 00000 n \ntrailer<</Size 3/Root 1 0 R>>\nstartxref\n118\n%%EOF"
    )
    upload_resp = await client.post(
        "/api/v1/barcode/upload",
        files={"file": ("delete_me.pdf", minimal_pdf, "application/pdf")},
    )
    assert upload_resp.status_code == 201
    inv_id = upload_resp.json()["id"]

    # Delete
    del_resp = await client.delete(f"/api/v1/barcode/{inv_id}")
    assert del_resp.status_code == 204

    # Verify it's not found
    get_resp = await client.get(f"/api/v1/barcode/{inv_id}")
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_deleted_invoice_not_in_list(client):
    """Soft-deleted invoice should not appear in GET / list."""
    minimal_pdf = (
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
        b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj "
        b"xref\n0 3\n0000000000 65535 f \n0000000009 00000 n \n"
        b"0000000058 00000 n \ntrailer<</Size 3/Root 1 0 R>>\nstartxref\n118\n%%EOF"
    )
    upload_resp = await client.post(
        "/api/v1/barcode/upload",
        files={"file": ("hide_me.pdf", minimal_pdf, "application/pdf")},
    )
    inv_id = upload_resp.json()["id"]
    await client.delete(f"/api/v1/barcode/{inv_id}")

    list_resp = await client.get("/api/v1/barcode")
    data = list_resp.json()
    ids = [item["id"] for item in data["items"]]
    assert inv_id not in ids


@pytest.mark.asyncio
async def test_upload_then_process_empty_items(client):
    """Process an invoice with no extracted items returns 400."""
    minimal_pdf = (
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
        b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj "
        b"xref\n0 3\n0000000000 65535 f \n0000000009 00000 n \n"
        b"0000000058 00000 n \ntrailer<</Size 3/Root 1 0 R>>\nstartxref\n118\n%%EOF"
    )
    upload_resp = await client.post(
        "/api/v1/barcode/upload",
        files={"file": ("empty.pdf", minimal_pdf, "application/pdf")},
    )
    inv_id = upload_resp.json()["id"]

    process_resp = await client.post(f"/api/v1/barcode/process/{inv_id}")
    assert process_resp.status_code == 400


@pytest.mark.asyncio
async def test_list_pagination(client):
    """List invoices with pagination parameters."""
    minimal_pdf = (
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
        b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj "
        b"xref\n0 3\n0000000000 65535 f \n0000000009 00000 n \n"
        b"0000000058 00000 n \ntrailer<</Size 3/Root 1 0 R>>\nstartxref\n118\n%%EOF"
    )
    for i in range(3):
        await client.post(
            "/api/v1/barcode/upload",
            files={"file": (f"inv_{i}.pdf", minimal_pdf, "application/pdf")},
        )

    response = await client.get("/api/v1/barcode?skip=0&limit=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["total"] >= 3
    assert data["page"] == 1
    assert data["size"] == 2


@pytest.mark.asyncio
async def test_export_invoice_not_found(client):
    """Export nonexistent invoice returns 404."""
    response = await client.post(f"/api/v1/barcode/export/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_process_all_no_pending(client):
    """Process-all with no pending invoices returns 0 counts."""
    response = await client.post("/api/v1/barcode/process-all")
    assert response.status_code == 200
    data = response.json()
    assert data["processed_count"] == 0
    assert data["reviewed_count"] == 0


@pytest.mark.asyncio
async def test_export_all_no_processed(client):
    """Export-all with no processed invoices returns 404."""
    response = await client.post("/api/v1/barcode/export-all")
    assert response.status_code == 404
