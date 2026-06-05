import pytest


@pytest.mark.asyncio
async def test_health(client):
    """Health endpoint returns ok."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_ready(client):
    """Ready endpoint returns ok."""
    response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


@pytest.mark.asyncio
async def test_upload_no_file(client):
    """Upload with no file returns 422."""
    response = await client.post("/api/v1/docs/upload")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_upload_invalid_extension(client):
    """Upload with non-PDF file returns 422."""
    response = await client.post(
        "/api/v1/docs/upload",
        files={"file": ("test.txt", b"hello world", "text/plain")},
    )
    assert response.status_code == 422
    data = response.json()
    assert "Only PDF files are allowed" in data["detail"]


@pytest.mark.asyncio
async def test_list_empty(client):
    """List documents when DB is empty returns empty list."""
    response = await client.get("/api/v1/docs")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []
    assert data["page"] == 1
    assert data["size"] == 100


@pytest.mark.asyncio
async def test_process_no_documents(client):
    """Process with no pending documents handles gracefully."""
    response = await client.post("/api/v1/docs/process")
    assert response.status_code == 200
    data = response.json()
    assert data["processed_count"] == 0
    assert data["duplicate_count"] == 0
    assert "0 documents" in data["message"]


@pytest.mark.asyncio
async def test_get_document_not_found(client):
    """Get nonexistent document returns 404."""
    response = await client.get("/api/v1/docs/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_document_not_found(client):
    """Delete nonexistent document returns 404."""
    response = await client.delete(
        "/api/v1/docs/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_document_invalid_uuid(client):
    """Get with invalid UUID returns 404."""
    response = await client.get("/api/v1/docs/not-a-uuid")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_document_invalid_uuid(client):
    """Delete with invalid UUID returns 404."""
    response = await client.delete("/api/v1/docs/not-a-uuid")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_export_no_documents(client):
    """Export with no processed documents returns Excel with headers only."""
    response = await client.get("/api/v1/docs/export")
    assert response.status_code == 200
    assert response.headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
