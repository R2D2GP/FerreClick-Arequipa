---
name: python-testing
description: Configuración y escritura de tests para Ferre Click con pytest. Use cuando necesite crear tests unitarios, de integración, fixtures, mocks, o verificar cobertura. Válido para testing de servicios, APIs, y GUIs.
---

# python-testing

Skill para testing con pytest en proyectos FastAPI.

## Configuración base (conftest.py)
```python
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from your_service.main import app

@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

@pytest_asyncio.fixture
async def db_session():
    # Setup test DB
    async with async_session() as session:
        yield session
        await session.rollback()
```

## Test de API
```python
@pytest.mark.asyncio
async def test_list_products(client: AsyncClient):
    response = await client.get("/api/v1/products")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
```

## Test con autenticación
```python
@pytest.mark.asyncio
async def test_create_movement_with_auth(client: AsyncClient):
    headers = {"Authorization": "Bearer test_token"}
    response = await client.post(
        "/api/v1/pos/movements",
        json={"type": "income", "concept": "test", "total": 100.0},
        headers=headers,
    )
    assert response.status_code == 201
```

## Mocks para dependencias externas
```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_with_mock_openai():
    with patch("your_service.services.llm.openai_chat") as mock:
        mock.return_value = {"choices": [{"message": {"content": "..."}}]}
        result = await your_service.call_llm("test prompt")
        assert result is not None
```

## Comandos
```bash
# Ejecutar todos los tests
pytest

# Con coverage
pytest --cov=services --cov-report=term-missing

# Test específico
pytest tests/test_products.py -k test_list

# En paralelo
pytest -n auto
```

## Reglas
- Coverage mínimo >80%
- Tests async con pytest-asyncio
- Nombres descriptivos: `test_<funcionalidad>_<escenario>`
- Una assertion por test idealmente (o pocas relacionadas)

## Agentes que usan esta skill
- testing
- todos

## Referencias
- `inicio/plans/06-roadmap-fases.md` (Fase 6 QA)
