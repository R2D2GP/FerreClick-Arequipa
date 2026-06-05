from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from services.shared.config import settings
from services.shared.database import Base, engine

# Import models so they register with Base.metadata before create_all
from services.docs_barcode.models.invoice import Invoice  # noqa: F401
from services.docs_barcode.routers.invoices import router as barcode_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure uploads directory exists
    Path("uploads").mkdir(exist_ok=True)

    # Create tables on startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="Ferre Click - Barcode Service",
    description="Código de Barra — processes supplier invoice PDFs, "
    "extracts product lines, matches against the catalog, "
    "and generates an Excel with barcode column.",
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

app.include_router(barcode_router)


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    """Readiness probe endpoint."""
    return {"status": "ready"}
