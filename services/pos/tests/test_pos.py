import uuid

import pytest

# ── Health / Ready ──────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_ready(client):
    response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


# ── Movements: Create ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_income(client):
    """Create an income movement with efectivo + yape, verify computed total."""
    response = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Venta del día",
            "type": "income",
            "payments": [
                {"method": "efectivo", "amount": 150.0, "sort_index": 0},
                {"method": "yape_eximp", "amount": 50.0, "sort_index": 1},
            ],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["concept"] == "Venta del día"
    assert data["type"] == "income"
    assert data["total"] == 200.0
    assert len(data["payments"]) == 2
    assert data["payments"][0]["method"] == "efectivo"
    assert data["payments"][0]["amount"] == 150.0
    assert data["payments"][0]["sort_index"] == 0
    assert data["payments"][1]["method"] == "yape_eximp"
    assert data["payments"][1]["amount"] == 50.0
    assert data["payments"][1]["sort_index"] == 1
    assert data["is_active"] is True
    assert data["date_group_id"] == "2026-05-27"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_create_expense(client):
    """Create an expense movement with a single flete payment."""
    response = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Flete urgente",
            "type": "expense",
            "payments": [
                {"method": "flete_1", "amount": 80.0, "sort_index": 0},
            ],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["concept"] == "Flete urgente"
    assert data["type"] == "expense"
    assert data["total"] == 80.0
    assert len(data["payments"]) == 1
    assert data["payments"][0]["method"] == "flete_1"


@pytest.mark.asyncio
async def test_create_movement_3_payments(client):
    """Create a movement with 3 payments — the max allowed."""
    response = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Tres pagos",
            "type": "income",
            "payments": [
                {"method": "efectivo", "amount": 100.0, "sort_index": 0},
                {"method": "yape_eximp", "amount": 50.0, "sort_index": 1},
                {"method": "bcp_eximp", "amount": 25.0, "sort_index": 2},
            ],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["total"] == 175.0
    assert len(data["payments"]) == 3


@pytest.mark.asyncio
async def test_create_movement_sin_client(client):
    """Create a movement without a client_id."""
    response = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Sin cliente",
            "type": "income",
            "payments": [
                {"method": "efectivo", "amount": 100.0, "sort_index": 0},
            ],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["client_id"] is None


@pytest.mark.asyncio
async def test_create_movement_invalid_type(client):
    """Create with invalid type returns 422 (Pydantic validation)."""
    response = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Bad type",
            "type": "invalid_type",
            "payments": [
                {"method": "efectivo", "amount": 100.0, "sort_index": 0},
            ],
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_movement_empty_concept(client):
    """Create with empty concept returns 422."""
    response = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "",
            "type": "income",
            "payments": [
                {"method": "efectivo", "amount": 100.0, "sort_index": 0},
            ],
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_movement_invalid_method(client):
    """Create with an unknown payment method returns 400."""
    response = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Bad method",
            "type": "income",
            "payments": [
                {"method": "unknown_method_xyz", "amount": 100.0, "sort_index": 0},
            ],
        },
    )
    assert response.status_code == 400
    assert "inválido" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_movement_empty_payments(client):
    """Create with empty payments list returns 422."""
    response = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "No payments",
            "type": "income",
            "payments": [],
        },
    )
    assert response.status_code == 422


# ── Movements: List ─────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_movements(client):
    """List returns paginated movements."""
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Movement A",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
        },
    )
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-28",
            "concept": "Movement B",
            "type": "expense",
            "payments": [{"method": "flete_1", "amount": 50.0, "sort_index": 0}],
        },
    )

    response = await client.get("/api/v1/movements")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 2
    assert len(data["items"]) >= 2
    assert data["page"] == 1
    assert data["size"] == 100


@pytest.mark.asyncio
async def test_list_movements_filter_type(client):
    """Filtering by type returns only matching movements."""
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Income only",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
        },
    )
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Expense only",
            "type": "expense",
            "payments": [{"method": "flete_1", "amount": 50.0, "sort_index": 0}],
        },
    )

    response = await client.get("/api/v1/movements?type=income")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["concept"] == "Income only"


@pytest.mark.asyncio
async def test_list_movements_filter_date_range(client):
    """Filtering by date range returns only movements in that range."""
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-01",
            "concept": "Early May",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
        },
    )
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-15",
            "concept": "Mid May",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
        },
    )
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-06-01",
            "concept": "June",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
        },
    )

    response = await client.get(
        "/api/v1/movements?date_from=2026-05-01&date_to=2026-05-31"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2


# ── Movements: Grouped ──────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_grouped_movements(client):
    """Grouped endpoint returns movements grouped by date."""
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Day 1 - A",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
        },
    )
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Day 1 - B",
            "type": "income",
            "payments": [{"method": "yape_eximp", "amount": 50.0, "sort_index": 0}],
        },
    )
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-28",
            "concept": "Day 2",
            "type": "expense",
            "payments": [{"method": "flete_1", "amount": 30.0, "sort_index": 0}],
        },
    )

    response = await client.get("/api/v1/movements/grouped")
    assert response.status_code == 200
    data = response.json()
    assert data["total_groups"] == 2
    assert data["total_movements"] == 3


# ── Movements: Get by ID ────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_movement_by_id(client):
    """Get a movement by its UUID."""
    create_resp = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Get me",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 200.0, "sort_index": 0}],
        },
    )
    created = create_resp.json()
    movement_id = created["id"]

    response = await client.get(f"/api/v1/movements/{movement_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == movement_id
    assert data["concept"] == "Get me"
    assert data["total"] == 200.0


@pytest.mark.asyncio
async def test_get_movement_not_found(client):
    """Get a nonexistent movement returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.get(f"/api/v1/movements/{fake_id}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Movement not found"


# ── Movements: Update ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_update_movement(client):
    """Update movement concept and payments."""
    create_resp = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Original concept",
            "type": "income",
            "payments": [
                {"method": "efectivo", "amount": 100.0, "sort_index": 0},
                {"method": "yape_eximp", "amount": 50.0, "sort_index": 1},
            ],
        },
    )
    created = create_resp.json()
    movement_id = created["id"]
    assert created["total"] == 150.0

    response = await client.put(
        f"/api/v1/movements/{movement_id}",
        json={
            "concept": "Updated concept",
            "payments": [
                {"method": "bcp_eximp", "amount": 300.0, "sort_index": 0},
            ],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["concept"] == "Updated concept"
    assert data["total"] == 300.0
    assert len(data["payments"]) == 1
    assert data["payments"][0]["method"] == "bcp_eximp"


@pytest.mark.asyncio
async def test_update_movement_not_found(client):
    """Update a nonexistent movement returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.put(
        f"/api/v1/movements/{fake_id}",
        json={"concept": "Ghost"},
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Movement not found"


@pytest.mark.asyncio
async def test_update_movement_empty_body(client):
    """Update with empty body returns 400."""
    create_resp = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Empty update test",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
        },
    )
    created = create_resp.json()

    response = await client.put(
        f"/api/v1/movements/{created['id']}",
        json={},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "No fields to update"


# ── Movements: Delete ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_movement(client):
    """Soft-delete a movement: returns 204, then GET returns 404."""
    create_resp = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "To delete",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
        },
    )
    created = create_resp.json()
    movement_id = created["id"]

    delete_resp = await client.delete(f"/api/v1/movements/{movement_id}")
    assert delete_resp.status_code == 204

    # Verify it's soft-deleted
    get_resp = await client.get(f"/api/v1/movements/{movement_id}")
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_date_group(client):
    """Delete an entire day's movements by date_group_id."""
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Day delete A",
            "type": "income",
            "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
        },
    )
    await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Day delete B",
            "type": "income",
            "payments": [{"method": "yape_eximp", "amount": 50.0, "sort_index": 0}],
        },
    )

    response = await client.delete("/api/v1/movements/date/2026-05-27")
    assert response.status_code == 200
    data = response.json()
    assert data["deleted"] == 2

    # Verify no movements remain for that date
    list_resp = await client.get("/api/v1/movements?q=Day+delete")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 0


# ── Movements: Reorder ──────────────────────────────────────────────


@pytest.mark.asyncio
async def test_reorder_movement(client):
    """Reorder a movement — all movements in date group get normalized sort_orders."""
    # Create 3 movements in same date
    ids = []
    for concept in ["First", "Second", "Third"]:
        resp = await client.post(
            "/api/v1/movements",
            json={
                "date": "2026-05-27",
                "concept": concept,
                "type": "income",
                "payments": [{"method": "efectivo", "amount": 100.0, "sort_index": 0}],
            },
        )
        ids.append(resp.json()["id"])

    # Move last (Third, idx 2) to first position (new_order=0)
    resp = await client.put(
        f"/api/v1/movements/{ids[2]}/reorder",
        json={"new_order": 0},
    )
    assert resp.status_code == 200

    # Verify grouped order: Third, First, Second
    grouped_resp = await client.get("/api/v1/movements/grouped?date_from=2026-05-27&date_to=2026-05-27")
    assert grouped_resp.status_code == 200
    groups = grouped_resp.json().get("groups", [])
    assert len(groups) == 1
    items = groups[0]["items"]
    concepts = [i["concept"] for i in items]
    assert concepts == ["Third", "First", "Second"], f"Expected Third,First,Second got {concepts}"


# ── Clients: Create ─────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_client(client):
    """Create a client with all fields."""
    response = await client.post(
        "/api/v1/clients",
        json={
            "name": "Juan Pérez",
            "document_id": "DNI12345678",
            "phone": "999888777",
            "email": "juan@example.com",
            "address": "Av. Principal 123",
            "notes": "Cliente frecuente",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Juan Pérez"
    assert data["document_id"] == "DNI12345678"
    assert data["phone"] == "999888777"
    assert data["email"] == "juan@example.com"
    assert data["address"] == "Av. Principal 123"
    assert data["notes"] == "Cliente frecuente"
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_create_client_minimal(client):
    """Create a client with only the required name field."""
    response = await client.post(
        "/api/v1/clients",
        json={"name": "Minimal Client"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Minimal Client"
    assert data["document_id"] is None
    assert data["phone"] is None
    assert data["email"] is None
    assert data["address"] is None
    assert data["notes"] is None


@pytest.mark.asyncio
async def test_create_client_duplicate_document_id(client):
    """Creating a client with an existing document_id returns 400."""
    await client.post(
        "/api/v1/clients",
        json={"name": "First", "document_id": "DOC001"},
    )
    response = await client.post(
        "/api/v1/clients",
        json={"name": "Second", "document_id": "DOC001"},
    )
    assert response.status_code == 400
    assert "documento" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_create_client_invalid_empty_name(client):
    """Creating a client with empty name returns 422."""
    response = await client.post(
        "/api/v1/clients",
        json={"name": ""},
    )
    assert response.status_code == 422


# ── Clients: List ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_clients(client):
    """List returns paginated clients."""
    await client.post("/api/v1/clients", json={"name": "Client A"})
    await client.post("/api/v1/clients", json={"name": "Client B"})

    response = await client.get("/api/v1/clients")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 2
    assert len(data["items"]) >= 2
    assert data["page"] == 1
    assert data["size"] == 100


@pytest.mark.asyncio
async def test_search_clients_by_name(client):
    """Search clients by name (case-insensitive partial match)."""
    await client.post(
        "/api/v1/clients",
        json={"name": "Carlos López", "phone": "111222333"},
    )
    await client.post(
        "/api/v1/clients",
        json={"name": "María García", "phone": "444555666"},
    )

    response = await client.get("/api/v1/clients?q=Carlos")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    for item in data["items"]:
        assert "Carlos" in item["name"]


# ── Clients: Get by ID ──────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_client_by_id(client):
    """Get a client by its UUID."""
    create_resp = await client.post(
        "/api/v1/clients",
        json={"name": "Find Me", "document_id": "DOCFIND"},
    )
    created = create_resp.json()
    client_id = created["id"]

    response = await client.get(f"/api/v1/clients/{client_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == client_id
    assert data["name"] == "Find Me"
    assert data["document_id"] == "DOCFIND"


@pytest.mark.asyncio
async def test_get_client_not_found(client):
    """Get a nonexistent client returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.get(f"/api/v1/clients/{fake_id}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Client not found"


# ── Clients: Update ─────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_update_client(client):
    """Update client fields."""
    create_resp = await client.post(
        "/api/v1/clients",
        json={"name": "Old Name", "phone": "000000000"},
    )
    created = create_resp.json()
    client_id = created["id"]

    response = await client.put(
        f"/api/v1/clients/{client_id}",
        json={"name": "New Name", "phone": "111222333"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "New Name"
    assert data["phone"] == "111222333"


@pytest.mark.asyncio
async def test_update_client_not_found(client):
    """Update a nonexistent client returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.put(
        f"/api/v1/clients/{fake_id}",
        json={"name": "Ghost"},
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Client not found"


@pytest.mark.asyncio
async def test_update_client_empty_body(client):
    """Update with empty body returns 400."""
    create_resp = await client.post(
        "/api/v1/clients",
        json={"name": "Empty Update"},
    )
    created = create_resp.json()

    response = await client.put(
        f"/api/v1/clients/{created['id']}",
        json={},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "No fields to update"


# ── Clients: Delete ─────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_client(client):
    """Soft-delete a client: returns 204, then GET returns 404."""
    create_resp = await client.post(
        "/api/v1/clients",
        json={"name": "To Delete"},
    )
    created = create_resp.json()
    client_id = created["id"]

    delete_resp = await client.delete(f"/api/v1/clients/{client_id}")
    assert delete_resp.status_code == 204

    # Verify it's soft-deleted
    get_resp = await client.get(f"/api/v1/clients/{client_id}")
    assert get_resp.status_code == 404


# ── Integration: Movement + Client ──────────────────────────────────


@pytest.mark.asyncio
async def test_create_movement_with_client(client):
    """Create a client, then create a movement referencing that client."""
    client_resp = await client.post(
        "/api/v1/clients",
        json={"name": "Client for Movement", "document_id": "INT001"},
    )
    assert client_resp.status_code == 201
    client_data = client_resp.json()
    client_id = client_data["id"]

    mov_resp = await client.post(
        "/api/v1/movements",
        json={
            "date": "2026-05-27",
            "concept": "Venta con cliente",
            "type": "income",
            "payments": [
                {"method": "efectivo", "amount": 250.0, "sort_index": 0},
            ],
            "client_id": client_id,
        },
    )
    assert mov_resp.status_code == 201
    mov_data = mov_resp.json()
    assert mov_data["client_id"] == client_id
    assert mov_data["concept"] == "Venta con cliente"
    assert mov_data["total"] == 250.0
