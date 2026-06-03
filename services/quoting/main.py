from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from services.catalog.models.product import Product  # noqa: F401 — register in Base.metadata
from services.quoting.models.quote import Quote, QuoteItem
from services.quoting.routers.quote import router as quote_router
from services.shared.config import settings
from services.shared.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSession(engine) as session:
        await session.execute(delete(QuoteItem))
        await session.execute(delete(Quote))
        await session.commit()
    yield
    await engine.dispose()


app = FastAPI(
    title="Ferre Click - Quoting Service",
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

app.include_router(quote_router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    return {"status": "ready"}
