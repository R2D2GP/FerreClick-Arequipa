import uuid

import pytest

from services.quoting.repositories.quote import QuoteRepository


@pytest.mark.asyncio
async def test_create_quote_persists(session):
    repo = QuoteRepository()
    data = {
        "raw_text": "Test quote",
        "type": "cotizador_ips",
        "items": [
            {
                "raw_product": "CODO IPS 1/2",
                "normalized_name": "CODO IPS 1/2 X 90",
                "product_id": uuid.uuid4(),
                "product_name": "CODO IPS 1/2 X 90",
                "requested_qty": 4,
                "requested_unit": "BOLSON",
                "converted_qty": 400,
                "converted_unit": "UNIDAD",
                "unit_price": 2.50,
                "total_price": 1000.00,
                "match_score": 95.0,
                "sort_order": 0,
            }
        ],
    }
    quote = await repo.create(session, data)
    assert quote.id is not None
    assert quote.raw_text == "Test quote"
    assert len(quote.items) == 1
    assert quote.items[0].raw_product == "CODO IPS 1/2"


@pytest.mark.asyncio
async def test_get_quote_by_id(session):
    repo = QuoteRepository()
    data = {
        "raw_text": "Get me",
        "type": "cotizador_ips",
        "items": [],
    }
    created = await repo.create(session, data)
    found = await repo.get_by_id(session, created.id)
    assert found is not None
    assert found.id == created.id


@pytest.mark.asyncio
async def test_get_quote_not_found(session):
    repo = QuoteRepository()
    found = await repo.get_by_id(session, uuid.uuid4())
    assert found is None


@pytest.mark.asyncio
async def test_delete_quote(session):
    repo = QuoteRepository()
    data = {"raw_text": "Delete me", "type": "cotizador_ips", "items": []}
    created = await repo.create(session, data)
    deleted = await repo.delete(session, created.id)
    assert deleted is True
    found = await repo.get_by_id(session, created.id)
    assert found is None


@pytest.mark.asyncio
async def test_list_quotes(session):
    repo = QuoteRepository()
    for i in range(3):
        await repo.create(session, {
            "raw_text": f"Quote {i}", "type": "cotizador_ips", "items": []
        })
    items, total = await repo.get_all(session)
    assert total == 3
    assert len(items) == 3
