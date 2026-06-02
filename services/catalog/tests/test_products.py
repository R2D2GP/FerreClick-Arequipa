import uuid

import pytest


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


@pytest.mark.asyncio
async def test_create_product(client):
    response = await client.post(
        "/api/v1/products",
        json={
            "name": "Test Product",
            "brand": "TestBrand",
            "price": 19.99,
            "unit": "pcs",
            "stock_qty": 100,
            "category": "Tools",
            "barcode": "123456789",
            "qty_per_pouch": 10,
            "qty_per_bulk": 50,
            "source": "manual",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Product"
    assert data["brand"] == "TestBrand"
    assert data["price"] == 19.99
    assert data["unit"] == "pcs"
    assert data["stock_qty"] == 100
    assert data["category"] == "Tools"
    assert data["barcode"] == "123456789"
    assert data["qty_per_pouch"] == 10
    assert data["qty_per_bulk"] == 50
    assert data["source"] == "manual"
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_create_product_minimal(client):
    """Create a product with only the required name field."""
    response = await client.post(
        "/api/v1/products",
        json={"name": "Minimal Product"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Minimal Product"
    assert data["price"] == 0.0
    assert data["stock_qty"] == 0
    assert data["source"] == "manual"
    assert data["is_active"] is True
    assert data["brand"] is None
    assert data["unit"] is None
    assert data["category"] is None
    assert data["barcode"] is None


@pytest.mark.asyncio
async def test_list_products(client):
    """List returns paginated products."""
    await client.post("/api/v1/products", json={"name": "Product A"})
    await client.post("/api/v1/products", json={"name": "Product B"})

    response = await client.get("/api/v1/products")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 2
    assert len(data["items"]) >= 2
    assert data["page"] == 1
    assert data["size"] == 100


@pytest.mark.asyncio
async def test_list_products_empty(client):
    """List returns empty when no products exist."""
    response = await client.get("/api/v1/products")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


@pytest.mark.asyncio
async def test_list_products_with_pagination(client):
    """Pagination skip/limit parameters work correctly."""
    for i in range(5):
        await client.post(
            "/api/v1/products",
            json={"name": f"Pagination Product {i}"},
        )

    response = await client.get("/api/v1/products?skip=0&limit=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["total"] >= 5
    assert data["page"] == 1
    assert data["size"] == 2

    # Second page
    response2 = await client.get("/api/v1/products?skip=2&limit=2")
    assert response2.status_code == 200
    data2 = response2.json()
    assert len(data2["items"]) == 2
    assert data2["page"] == 2
    assert data2["size"] == 2


@pytest.mark.asyncio
async def test_list_products_filter_category(client):
    """Filtering by category returns only matching products."""
    await client.post(
        "/api/v1/products",
        json={"name": "Hammer", "category": "Tools"},
    )
    await client.post(
        "/api/v1/products",
        json={"name": "Nails", "category": "Hardware"},
    )

    response = await client.get("/api/v1/products?category=Tools")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    for item in data["items"]:
        assert item["category"] == "Tools"


@pytest.mark.asyncio
async def test_get_product_by_id(client):
    """Get product by UUID returns matching product."""
    create_resp = await client.post(
        "/api/v1/products",
        json={"name": "GetById Product"},
    )
    created = create_resp.json()
    product_id = created["id"]

    response = await client.get(f"/api/v1/products/{product_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == product_id
    assert data["name"] == "GetById Product"


@pytest.mark.asyncio
async def test_get_product_not_found(client):
    """Get by nonexistent UUID returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.get(f"/api/v1/products/{fake_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_product(client):
    """Update product fields."""
    create_resp = await client.post(
        "/api/v1/products",
        json={"name": "Old Name", "price": 10.0},
    )
    created = create_resp.json()
    product_id = created["id"]

    response = await client.put(
        f"/api/v1/products/{product_id}",
        json={"name": "New Name", "price": 25.99},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "New Name"
    assert data["price"] == 25.99
    # Fields not sent should remain unchanged
    assert data["stock_qty"] == 0


@pytest.mark.asyncio
async def test_update_product_not_found(client):
    """Update nonexistent product returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.put(
        f"/api/v1/products/{fake_id}",
        json={"name": "Ghost"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_product(client):
    """Delete soft-deletes a product (is_active=False)."""
    create_resp = await client.post(
        "/api/v1/products",
        json={"name": "To Delete"},
    )
    created = create_resp.json()
    product_id = created["id"]

    response = await client.delete(f"/api/v1/products/{product_id}")
    assert response.status_code == 204

    # Verify it's soft-deleted — GET should return 404
    get_resp = await client.get(f"/api/v1/products/{product_id}")
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_product_not_found(client):
    """Delete nonexistent product returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.delete(f"/api/v1/products/{fake_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_search_products(client):
    """Search by name (case-insensitive partial match)."""
    await client.post(
        "/api/v1/products",
        json={"name": "Martillo"},
    )
    await client.post(
        "/api/v1/products",
        json={"name": "Martillo Demoledor"},
    )
    await client.post(
        "/api/v1/products",
        json={"name": "Clavos"},
    )

    response = await client.get("/api/v1/products/search?q=Martillo")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 2
    for item in data["items"]:
        assert "Martillo" in item["name"]


@pytest.mark.asyncio
async def test_search_products_no_results(client):
    """Search with no matching results returns empty list."""
    response = await client.get(
        "/api/v1/products/search?q=ZZZZNOTEXIST"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


@pytest.mark.asyncio
async def test_import_from_excel(client):
    """Import products from Excel-style row data."""
    rows = [
        {
            "PRODUCTO": "Excel Product 1",
            "PRECIO": "15.50",
            "CANTIDAD POR BOLSITA": "5",
            "CANTIDAD POR BOLSÓN": "100",
            "ID": "101",
            "MARCA": "ExcelBrand",
            "UNIDAD": "pcs",
            "CANTIDAD": "200",
            "CATEGORÍA": "Tools",
            "CÓDIGO": "EXC001",
        },
        {
            "PRODUCTO": "Excel Product 2",
            "PRECIO": "25.00",
            "CANTIDAD POR BOLSITA": None,
            "CANTIDAD POR BOLSÓN": None,
            "ID": "102",
            "MARCA": None,
            "UNIDAD": "kg",
            "CANTIDAD": "50",
            "CATEGORÍA": "Hardware",
            "CÓDIGO": "EXC002",
        },
    ]
    response = await client.post("/api/v1/products/import", json=rows)
    assert response.status_code == 201
    data = response.json()
    assert data["imported"] == 2

    # Verify they were created
    search_resp = await client.get(
        "/api/v1/products/search?q=Excel"
    )
    assert search_resp.status_code == 200
    search_data = search_resp.json()
    assert search_data["total"] >= 2

    # Import again — should skip duplicates (same legacy_id)
    response2 = await client.post(
        "/api/v1/products/import", json=rows
    )
    assert response2.status_code == 201
    data2 = response2.json()
    assert data2["imported"] == 0


@pytest.mark.asyncio
async def test_get_product_invalid_uuid(client):
    """Get with invalid UUID returns 404."""
    response = await client.get("/api/v1/products/not-a-uuid")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_product_invalid_uuid(client):
    """Update with invalid UUID returns 404."""
    response = await client.put(
        "/api/v1/products/not-a-uuid",
        json={"name": "Test"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_product_invalid_uuid(client):
    """Delete with invalid UUID returns 404."""
    response = await client.delete("/api/v1/products/not-a-uuid")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_product_empty_body(client):
    """Update with empty body returns 400."""
    create_resp = await client.post(
        "/api/v1/products",
        json={"name": "Empty Update"},
    )
    created = create_resp.json()
    product_id = created["id"]

    response = await client.put(
        f"/api/v1/products/{product_id}",
        json={},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "No fields to update"


@pytest.mark.asyncio
async def test_list_products_filter_source(client):
    """Filtering by source returns only matching products."""
    await client.post(
        "/api/v1/products",
        json={"name": "Manual Product", "source": "manual"},
    )
    await client.post(
        "/api/v1/products",
        json={"name": "Excel Product", "source": "excel"},
    )

    response = await client.get("/api/v1/products?source=manual")
    assert response.status_code == 200
    data = response.json()
    for item in data["items"]:
        assert item["source"] == "manual"


@pytest.mark.asyncio
async def test_import_from_excel_no_legacy_id(client):
    """Import products without legacy_id creates new records each time."""
    rows = [
        {
            "PRODUCTO": "No Legacy Product",
            "PRECIO": "10.00",
            "CANTIDAD POR BOLSITA": None,
            "CANTIDAD POR BOLSÓN": None,
            "ID": None,
            "MARCA": None,
            "UNIDAD": None,
            "CANTIDAD": "100",
            "CATEGORÍA": None,
            "CÓDIGO": None,
        },
    ]
    response = await client.post("/api/v1/products/import", json=rows)
    assert response.status_code == 201
    assert response.json()["imported"] == 1

    # Second import — no legacy_id, so creates another
    response2 = await client.post(
        "/api/v1/products/import", json=rows
    )
    assert response2.status_code == 201
    assert response2.json()["imported"] == 1


# ── Validation (Pydantic) ──────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_product_empty_name(client):
    """Product with empty name should return 422."""
    response = await client.post(
        "/api/v1/products",
        json={"name": ""},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_product_negative_price(client):
    """Product with negative price should return 422."""
    response = await client.post(
        "/api/v1/products",
        json={"name": "Negative", "price": -1},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_product_name_too_long(client):
    """Product with name >200 chars should return 422."""
    response = await client.post(
        "/api/v1/products",
        json={"name": "A" * 201},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_product_negative_stock(client):
    """Product with negative stock_qty should return 422."""
    response = await client.post(
        "/api/v1/products",
        json={"name": "NegStock", "stock_qty": -5},
    )
    assert response.status_code == 422


# ── Soft-delete behavior ───────────────────────────────────────────


@pytest.mark.asyncio
async def test_deleted_product_not_in_list(client):
    """Soft-deleted product should not appear in GET /products."""
    resp = await client.post(
        "/api/v1/products", json={"name": "To Hide"}
    )
    pid = resp.json()["id"]
    await client.delete(f"/api/v1/products/{pid}")

    list_resp = await client.get("/api/v1/products")
    ids = [item["id"] for item in list_resp.json()["items"]]
    assert pid not in ids


@pytest.mark.asyncio
async def test_deleted_product_not_in_search(client):
    """Soft-deleted product should not appear in search results."""
    resp = await client.post(
        "/api/v1/products", json={"name": "HideFromSearch"}
    )
    pid = resp.json()["id"]
    await client.delete(f"/api/v1/products/{pid}")

    search_resp = await client.get(
        "/api/v1/products/search?q=HideFromSearch"
    )
    assert search_resp.json()["total"] == 0


@pytest.mark.asyncio
async def test_update_deleted_product(client):
    """Updating a soft-deleted product (without reactivating) returns 404."""
    resp = await client.post(
        "/api/v1/products", json={"name": "DeleteMe"}
    )
    pid = resp.json()["id"]
    await client.delete(f"/api/v1/products/{pid}")

    update_resp = await client.put(
        f"/api/v1/products/{pid}",
        json={"name": "Still Deleted"},
    )
    assert update_resp.status_code == 404


@pytest.mark.asyncio
async def test_reactivate_product(client):
    """Soft-deleted product can be reactivated with is_active=true."""
    resp = await client.post(
        "/api/v1/products", json={"name": "ReactivateMe"}
    )
    pid = resp.json()["id"]
    await client.delete(f"/api/v1/products/{pid}")

    reactivate_resp = await client.put(
        f"/api/v1/products/{pid}",
        json={"is_active": True},
    )
    assert reactivate_resp.status_code == 200

    # Should appear in list again
    list_resp = await client.get("/api/v1/products")
    ids = [item["id"] for item in list_resp.json()["items"]]
    assert pid in ids


# ── Pagination edge cases ──────────────────────────────────────────


@pytest.mark.asyncio
async def test_pagination_limit_zero(client):
    """limit=0 returns empty items with correct total."""
    await client.post("/api/v1/products", json={"name": "One"})
    response = await client.get("/api/v1/products?skip=0&limit=0")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 1
    assert data["page"] == 1
    assert data["size"] == 0


@pytest.mark.asyncio
async def test_pagination_negative_params(client):
    """Negative skip/limit should not crash (treated gracefully)."""
    await client.post("/api/v1/products", json={"name": "Solo"})
    response = await client.get("/api/v1/products?skip=-1&limit=-5")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_pagination_beyond_data(client):
    """Page beyond available data returns empty items."""
    for i in range(3):
        await client.post(
            "/api/v1/products",
            json={"name": f"Pagination Beyond {i}"},
        )
    response = await client.get("/api/v1/products?skip=100&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 3


# ── Search edge cases ──────────────────────────────────────────────


@pytest.mark.asyncio
async def test_search_empty_query(client):
    """Empty query string returns all products."""
    await client.post("/api/v1/products", json={"name": "Alpha"})
    await client.post("/api/v1/products", json={"name": "Beta"})
    response = await client.get("/api/v1/products/search?q=")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 2


@pytest.mark.asyncio
async def test_search_sql_wildcards(client):
    """Search with SQL wildcard chars should not crash."""
    await client.post("/api/v1/products", json={"name": "Widget"})
    response = await client.get("/api/v1/products/search?q=%")
    assert response.status_code == 200
    # % is a LIKE wildcard, so it matches everything


@pytest.mark.asyncio
async def test_search_leading_trailing_spaces(client):
    """Search query with extra spaces should still match (or at least not crash)."""
    await client.post(
        "/api/v1/products", json={"name": "Martillo"}
    )
    response = await client.get(
        "/api/v1/products/search?q=%20%20Martillo%20%20"
    )
    assert response.status_code == 200


# ── Import edge cases ──────────────────────────────────────────────


@pytest.mark.asyncio
async def test_import_empty_rows(client):
    """Empty rows list should import 0 products."""
    response = await client.post("/api/v1/products/import", json=[])
    assert response.status_code == 201
    assert response.json()["imported"] == 0


@pytest.mark.asyncio
async def test_import_legacy_id_zero(client):
    """legacy_id=0 should still be deduplicated (bugfix)."""
    rows = [
        {
            "PRODUCTO": "Zero Legacy",
            "PRECIO": "5.00",
            "ID": "0",
        },
    ]
    resp1 = await client.post("/api/v1/products/import", json=rows)
    assert resp1.status_code == 201
    assert resp1.json()["imported"] == 1

    resp2 = await client.post("/api/v1/products/import", json=rows)
    assert resp2.status_code == 201
    assert resp2.json()["imported"] == 0


@pytest.mark.asyncio
async def test_import_no_producto_key(client):
    """Row without PRODUCTO key should still be imported."""
    rows = [{"PRECIO": "10.00"}]
    response = await client.post("/api/v1/products/import", json=rows)
    assert response.status_code == 201
    assert response.json()["imported"] == 1


@pytest.mark.asyncio
async def test_import_non_numeric_price(client):
    """Non-numeric price falls back to 0.0."""
    rows = [
        {
            "PRODUCTO": "Bad Price",
            "PRECIO": "no-numero",
        },
    ]
    response = await client.post("/api/v1/products/import", json=rows)
    assert response.status_code == 201
    assert response.json()["imported"] == 1

    # Verify price was set to 0.0
    search = await client.get(
        "/api/v1/products/search?q=Bad+Price"
    )
    assert search.json()["items"][0]["price"] == 0.0


# ── Combined filters ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_products_filter_category_and_source(client):
    """Filtering by both category and source returns matching products."""
    await client.post(
        "/api/v1/products",
        json={"name": "A", "category": "Tools", "source": "excel"},
    )
    await client.post(
        "/api/v1/products",
        json={"name": "B", "category": "Tools", "source": "manual"},
    )
    await client.post(
        "/api/v1/products",
        json={"name": "C", "category": "Hardware", "source": "excel"},
    )

    response = await client.get(
        "/api/v1/products?category=Tools&source=excel"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    for item in data["items"]:
        assert item["category"] == "Tools"
        assert item["source"] == "excel"


# ── Extra fields ──────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_product_extra_fields(client):
    """Extra fields in request body should be ignored."""
    response = await client.post(
        "/api/v1/products",
        json={
            "name": "Extra Fields",
            "price": 99.99,
            "unknown_field": "should be ignored",
            "another_extra": 123,
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Extra Fields"
    assert data["price"] == 99.99
