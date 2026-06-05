import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from services.quoting.main import app
from services.quoting.routers.quote import (
    get_llm_client,
    get_matcher,
    get_product_provider,
    get_repository,
)
from services.quoting.services.converter import UnitConverter
from services.quoting.services.exporter import ExcelExporter
from services.quoting.services.matcher import ProductMatcher
from services.quoting.services.normalizer import Normalizer
from services.shared.database import Base, get_session

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_quoting.db"

TEST_PRODUCTS = [
    {
        "id": "a1111111-1111-1111-1111-111111111111",
        "name": "CODO IPS 1/2 X 90",
        "price": 2.50,
        "qty_per_pouch": 10,
        "qty_per_bulk": 100,
    },
    {
        "id": "b2222222-2222-2222-2222-222222222222",
        "name": "TEE IPS 3/4",
        "price": 3.00,
        "qty_per_pouch": 8,
        "qty_per_bulk": 50,
    },
    {
        "id": "c3333333-3333-3333-3333-333333333333",
        "name": "TUBO IPS 1/2 X 5MT",
        "price": 15.00,
        "qty_per_pouch": None,
        "qty_per_bulk": None,
    },
]


@pytest.fixture
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    yield engine
    await engine.dispose()


@pytest.fixture(autouse=True)
async def reset_db(engine):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def session(engine):
    session_maker = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_maker() as s:
        yield s


class MockLLMClient:
    def __init__(self):
        self.cost_tracker = self._MockCostTracker()

    @property
    def api_key_available(self):
        return True

    class _MockCostTracker:
        def __init__(self):
            self.input_tokens = 0
            self.output_tokens = 0
            self.cache_hits = 0
            self.cache_misses = 0

        def track_cache_hit(self):
            self.cache_hits += 1

        def track_cache_miss(self):
            self.cache_misses += 1

        def track_input(self, n):
            self.input_tokens += n

        def track_output(self, n):
            self.output_tokens += n

        def get_total_cost(self):
            return 0.0

        def get_estimated_savings(self):
            return 0.0

    async def chat(self, messages, temperature=0.1, use_cache=True):
        return (
            "CODO IPS 1/2 X 90 -> 4 BOLSON\n"
            "TEE IPS 3/4 -> 2 BOLSITA\n"
            "TUBO IPS 1/2 X 5MT -> 10 METRO"
        )

    def clear_cache(self):
        pass


@pytest.fixture
def mock_llm():
    return MockLLMClient()


@pytest.fixture
def test_normalizer(mock_llm):
    return Normalizer(llm_client=mock_llm)


@pytest.fixture
def test_matcher():
    return ProductMatcher(product_provider=lambda: TEST_PRODUCTS)


@pytest.fixture
def test_converter():
    return UnitConverter()


@pytest.fixture
def test_exporter():
    return ExcelExporter()


@pytest.fixture
def test_repo():
    return get_repository()


def override_product_provider():
    return TEST_PRODUCTS


def override_llm_client():
    return MockLLMClient()


def override_matcher():
    return ProductMatcher(product_provider=lambda: TEST_PRODUCTS)


@pytest.fixture
async def client(session):
    async def override_get_session():
        yield session

    app.dependency_overrides[get_product_provider] = override_product_provider
    app.dependency_overrides[get_llm_client] = override_llm_client
    app.dependency_overrides[get_matcher] = override_matcher
    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
