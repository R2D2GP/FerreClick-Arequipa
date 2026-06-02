import uuid

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_ready(client: AsyncClient):
    response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


@pytest.mark.asyncio
async def test_normalize_endpoint(client: AsyncClient):
    response = await client.post(
        "/api/v1/quotes/normalize",
        json={"texto": "Necesito 4 bolsones de codo IPS"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "productos" in data
    assert len(data["productos"]) > 0


@pytest.mark.asyncio
async def test_process_endpoint(client: AsyncClient):
    response = await client.post(
        "/api/v1/quotes/process",
        json={"texto": "4 bolsones de codo IPS 1/2 y 2 bolsitas de tee IPS 3/4"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert data["total_items"] >= 1
    assert "subtotal" in data


@pytest.mark.asyncio
async def test_create_quote_endpoint(client: AsyncClient):
    response = await client.post(
        "/api/v1/quotes",
        json={
            "raw_text": "Test quote",
            "type": "cotizador_ips",
            "items": [
                {
                    "raw_product": "CODO IPS 1/2",
                    "normalized_name": "CODO IPS 1/2 X 90",
                    "requested_qty": 4,
                    "requested_unit": "BOLSON",
                    "converted_qty": 400,
                    "converted_unit": "UNIDAD",
                    "unit_price": 2.50,
                    "total_price": 1000.00,
                    "match_score": 95.0,
                }
            ],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["raw_text"] == "Test quote"
    assert len(data["items"]) == 1
    assert data["subtotal"] == 1000.0


@pytest.mark.asyncio
async def test_process_and_create_endpoint(client: AsyncClient):
    response = await client.post(
        "/api/v1/quotes/process-and-create",
        json={"texto": "4 bolsones de codo IPS 1/2", "mode": "ips"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "cotizador_ips"
    assert len(data["items"]) >= 1
    assert "id" in data


@pytest.mark.asyncio
async def test_list_quotes_endpoint(client: AsyncClient):
    await client.post(
        "/api/v1/quotes",
        json={"raw_text": "Q1", "type": "cotizador_ips", "items": []},
    )
    response = await client.get("/api/v1/quotes")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


@pytest.mark.asyncio
async def test_get_quote_by_id_endpoint(client: AsyncClient):
    create_resp = await client.post(
        "/api/v1/quotes",
        json={"raw_text": "Q to get", "type": "cotizador_ips", "items": []},
    )
    qid = create_resp.json()["id"]
    response = await client.get(f"/api/v1/quotes/{qid}")
    assert response.status_code == 200
    assert response.json()["raw_text"] == "Q to get"


@pytest.mark.asyncio
async def test_get_quote_not_found(client: AsyncClient):
    response = await client.get(f"/api/v1/quotes/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_quote_endpoint(client: AsyncClient):
    create_resp = await client.post(
        "/api/v1/quotes",
        json={"raw_text": "Q to delete", "type": "cotizador_ips", "items": []},
    )
    qid = create_resp.json()["id"]
    response = await client.delete(f"/api/v1/quotes/{qid}")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_quote_not_found(client: AsyncClient):
    response = await client.delete(f"/api/v1/quotes/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_validation_empty_text(client: AsyncClient):
    response = await client.post(
        "/api/v1/quotes/normalize",
        json={"texto": ""},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_export_quote(client: AsyncClient):
    create_resp = await client.post(
        "/api/v1/quotes",
        json={
            "raw_text": "Q to export",
            "type": "cotizador_ips",
            "items": [
                {
                    "raw_product": "CODO IPS 1/2",
                    "normalized_name": "CODO IPS 1/2 X 90",
                    "requested_qty": 4,
                    "requested_unit": "BOLSON",
                    "converted_qty": 400,
                    "converted_unit": "UNIDAD",
                    "unit_price": 2.50,
                    "total_price": 1000.00,
                    "match_score": 95.0,
                }
            ],
        },
    )
    qid = create_resp.json()["id"]
    response = await client.post(f"/api/v1/quotes/{qid}/export")
    assert response.status_code == 200
    assert response.headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
