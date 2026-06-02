from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..shared.database import Base, engine

# Import models so they register with Base.metadata before create_all
from .models.document import Document  # noqa: F401
from .models.vendor import VendorMapping  # noqa: F401
from .routers.documents import router as documents_router
from .routers.vendors import router as vendors_router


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
    title="Ferre Click - Docs Reader Service",
    description="Lector PDFs — extract data from PDF notes and export to Excel",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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
