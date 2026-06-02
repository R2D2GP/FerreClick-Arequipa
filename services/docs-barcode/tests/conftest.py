"""Test configuration for docs-barcode service.

Uses importlib to load modules since the package name contains hyphens,
which are not valid in Python import statements.
"""
import importlib
import sys
from pathlib import Path

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Ensure project root is FIRST in sys.path so that the top-level
# `services/` package is found before the `docs-barcode/services/`
# sub-package. pytest auto-adds the test file's package directories,
# which can cause shadowing if `docs-barcode` comes before project root.
_project_root = str(Path(__file__).resolve().parent.parent.parent.parent)
if _project_root in sys.path:
    sys.path.remove(_project_root)
sys.path.insert(0, _project_root)

# Remove any paths that are inside the docs-barcode package to avoid
# shadowing the top-level `services` package
for _p in list(sys.path):
    if "docs-barcode" in _p and _p != _project_root:
        sys.path.remove(_p)

# Load shared database module via importlib
_db_mod = importlib.import_module("services.shared.database")
Base = _db_mod.Base
get_session = _db_mod.get_session

# Load the app module via importlib (supports hyphens in names)
_main_mod = importlib.import_module("services.docs-barcode.main")
app = _main_mod.app

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_barcode.db"


@pytest_asyncio.fixture
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def reset_db(engine):
    """Reset database before each test to ensure isolation."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


@pytest_asyncio.fixture
async def session(engine):
    session_maker = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_maker() as s:
        yield s


@pytest_asyncio.fixture
async def client(session):
    async def override_get_session():
        yield session

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
