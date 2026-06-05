from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from services.shared.config import settings
from services.shared.database import Base, engine

# Import models so they register with Base.metadata before create_all
from services.docs_reader.models.document import Document  # noqa: F401
from services.docs_reader.models.vendor import VendorMapping  # noqa: F401
from services.docs_reader.routers.documents import router as documents_router
from services.docs_reader.routers.vendors import router as vendors_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure uploads directory exists
    Path("uploads").mkdir(exist_ok=True)

    # Create tables on startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Add original_filename column if missing (existing DBs)
        try:
            await conn.execute(
                text("ALTER TABLE documents ADD COLUMN original_filename VARCHAR(255)")
            )
        except Exception:
            pass
    yield
    await engine.dispose()


app = FastAPI(
    title="Ferre Click - Docs Reader Service",
    description="Lector PDFs — extract data from PDF notes and export to Excel",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)
app.include_router(vendors_router)


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    """Readiness probe endpoint."""
    return {"status": "ready"}
