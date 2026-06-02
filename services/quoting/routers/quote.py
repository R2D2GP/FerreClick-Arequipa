import uuid

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from services.catalog.repositories.product import ProductRepository
from services.quoting.llm.client import LLMClient
from services.quoting.repositories.quote import QuoteRepository
from services.quoting.schemas.quote import (
    CreateFromProcessRequest,
    NormalizedProduct,
    NormalizeRequest,
    NormalizeResponse,
    ProcessRequest,
    ProcessResponse,
    QuoteCreate,
    QuoteListResponse,
    QuoteResponse,
)
from services.quoting.services.converter import UnitConverter
from services.quoting.services.exporter import ExcelExporter
from services.quoting.services.matcher import ProductMatcher, TfidfMatcher
from services.quoting.services.normalizer import Normalizer
from services.quoting.services.quote import QuoteService
from services.shared.database import get_session

router = APIRouter(prefix="/api/v1/quotes")


async def get_product_provider():
    repo = ProductRepository()
    async for session in get_session():
        products, _ = await repo.get_all(session, limit=10000)
        return [
            {
                "id": str(p.id),
                "name": p.name,
                "price": float(p.price) if p.price is not None else None,
                "qty_per_pouch": p.qty_per_pouch,
                "qty_per_bulk": p.qty_per_bulk,
            }
            for p in products if p.is_active and p.brand == "IPS"
        ]


def get_llm_client():
    return LLMClient()


def get_normalizer(llm: LLMClient = Depends(get_llm_client)):
    return Normalizer(llm_client=llm)


def get_converter():
    return UnitConverter()


def get_exporter():
    return ExcelExporter()


def get_repository():
    return QuoteRepository()


async def get_matcher(products: list = Depends(get_product_provider)):
    return ProductMatcher(product_provider=lambda: products)


async def get_all_product_provider():
    repo = ProductRepository()
    async for session in get_session():
        products, _ = await repo.get_all(session, limit=10000)
        return [
            {
                "id": str(p.id),
                "name": p.name,
                "price": float(p.price) if p.price is not None else None,
                "qty_per_pouch": p.qty_per_pouch,
                "qty_per_bulk": p.qty_per_bulk,
            }
            for p in products if p.is_active
        ]


async def get_nota_matcher(products: list = Depends(get_all_product_provider)):
    return TfidfMatcher(products)


async def get_nota_session():
    async for session in get_session():
        yield session


async def get_nota_quote_service(
    repo: QuoteRepository = Depends(get_repository),
    matcher: ProductMatcher = Depends(get_nota_matcher),
    exporter: ExcelExporter = Depends(get_exporter),
    session: AsyncSession = Depends(get_nota_session),
):
    from services.quoting.repositories.client import ClientRepository as QuotingClientRepo
    return QuoteService(
        repository=repo,
        normalizer=None,
        matcher=matcher,
        converter=None,
        exporter=exporter,
        client_repo=QuotingClientRepo(session),
    )


async def get_quote_service(
    repo: QuoteRepository = Depends(get_repository),
    normalizer: Normalizer = Depends(get_normalizer),
    matcher: ProductMatcher = Depends(get_matcher),
    converter: UnitConverter = Depends(get_converter),
    exporter: ExcelExporter = Depends(get_exporter),
):
    return QuoteService(
        repository=repo,
        normalizer=normalizer,
        matcher=matcher,
        converter=converter,
        exporter=exporter,
    )


@router.post("/normalize", response_model=NormalizeResponse)
async def normalize_text(
    request: NormalizeRequest,
    normalizer: Normalizer = Depends(get_normalizer),
):
    productos = await normalizer.normalize(request.texto)
    return NormalizeResponse(
        productos=[NormalizedProduct(**p) for p in productos],
    )


@router.post("/process", response_model=ProcessResponse)
async def process_text(
    request: ProcessRequest,
    service: QuoteService = Depends(get_quote_service),
):
    return await service.process_text(request.texto)


@router.post("/process-nota", response_model=ProcessResponse)
async def process_nota_text(
    request: ProcessRequest,
    service: QuoteService = Depends(get_nota_quote_service),
):
    return await service.process_nota_text(request.texto)


@router.post("", response_model=QuoteResponse, status_code=status.HTTP_201_CREATED)
async def create_quote(
    data: QuoteCreate,
    session: AsyncSession = Depends(get_session),
    service: QuoteService = Depends(get_quote_service),
):
    return await service.create_quote(session, data)


@router.post(
    "/process-and-create",
    response_model=QuoteResponse,
    status_code=status.HTTP_201_CREATED,
)
async def process_and_create(
    request: ProcessRequest,
    session: AsyncSession = Depends(get_session),
    service: QuoteService = Depends(get_quote_service),
):
    quote_type = "cotizador_ips"
    if request.mode == "nota":
        quote_type = "nota_excel"
    elif request.mode == "auto":
        has_client_keywords = any(
            kw in request.texto.lower()
            for kw in ["cliente:", "cliente ", "dni:", "dni ", "vendedor:", "vendedor "]
        )
        quote_type = "nota_excel" if has_client_keywords else "cotizador_ips"

    return await service.process_and_create(
        session=session,
        text=request.texto,
        quote_type=quote_type,
    )


@router.post(
    "/create-from-process",
    response_model=QuoteResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_from_process(
    request: CreateFromProcessRequest,
    session: AsyncSession = Depends(get_session),
    service: QuoteService = Depends(get_quote_service),
):
    return await service.create_from_process(session, request)


@router.get("", response_model=QuoteListResponse)
async def list_quotes(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    type_filter: str | None = Query(None, alias="type"),
    session: AsyncSession = Depends(get_session),
    service: QuoteService = Depends(get_quote_service),
):
    return await service.list_quotes(session, skip=skip, limit=limit, type_filter=type_filter)


@router.get("/{quote_id}", response_model=QuoteResponse)
async def get_quote(
    quote_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    service: QuoteService = Depends(get_quote_service),
):
    return await service.get_quote(session, quote_id)


@router.delete("/{quote_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_quote(
    quote_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    service: QuoteService = Depends(get_quote_service),
):
    await service.delete_quote(session, quote_id)


@router.post("/{quote_id}/export")
async def export_quote(
    quote_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    service: QuoteService = Depends(get_quote_service),
):
    data = await service.export_quote(session, quote_id)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="cotizacion_{quote_id}.xlsx"'},
    )
