import json
import uuid

from fastapi import HTTPException
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from services.quoting.models.quote import Quote, QuoteItem
from services.quoting.repositories.quote import QuoteRepository
from services.quoting.schemas.quote import (
    CreateFromProcessRequest,
    ProcessItem,
    ProcessResponse,
    QuoteCreate,
    QuoteItemCreate,
    QuoteListResponse,
    QuoteResponse,
)
from services.quoting.repositories.client import ClientRepository as QuotingClientRepository
from services.quoting.services.converter import UnitConverter
from services.quoting.services.exporter import ExcelExporter
from services.quoting.services.matcher import ProductMatcher
from services.quoting.parsers.nota_excel import NotaExcelParser
from services.quoting.services.normalizer import Normalizer


class QuoteService:
    def __init__(
        self,
        repository: QuoteRepository,
        normalizer: Normalizer | None = None,
        matcher: ProductMatcher | None = None,
        converter: UnitConverter | None = None,
        exporter: ExcelExporter | None = None,
        client_repo: QuotingClientRepository | None = None,
    ):
        self.repository = repository
        self.normalizer = normalizer
        self.matcher = matcher
        self.converter = converter
        self.exporter = exporter
        self.client_repo = client_repo

    async def process_text(self, text: str) -> ProcessResponse:
        normalized = await self.normalizer.normalize(text)
        items: list[ProcessItem] = []
        matched_count = 0
        unmatched_count = 0
        subtotal = 0.0

        for idx, n in enumerate(normalized):
            product_name = n["producto"]
            match = self.matcher.match(product_name)

            item = ProcessItem(
                producto=product_name,
                cantidad=n["cantidad"],
                unidad=n["unidad"],
            )

            if match:
                item.matched = True
                item.product_id = match.product_id
                item.producto_exacto = match.product_exacto
                item.cantidad_bolsita = match.cantidad_bolsita
                item.cantidad_bolson = match.cantidad_bolson
                item.precio = match.price
                item.score = match.score

                conv = self.converter.convert(n["cantidad"], n["unidad"], match)
                item.converted_qty = conv.cantidad
                item.converted_unit = conv.unidad

                if match.price is not None:
                    item.total_price = self.converter.calculate_price(conv.cantidad, match.price)
                    subtotal += item.total_price or 0

                matched_count += 1
            else:
                unmatched_count += 1
                item.converted_qty = float(n["cantidad"])
                item.converted_unit = n["unidad"]

            items.append(item)

        return ProcessResponse(
            items=items,
            total_items=len(items),
            subtotal=round(subtotal, 2),
            matched_count=matched_count,
            unmatched_count=unmatched_count,
        )

    async def process_nota_text(self, text: str) -> ProcessResponse:
        parser = NotaExcelParser()
        parsed = parser.parse(text)

        items: list[ProcessItem] = []
        matched_count = 0
        unmatched_count = 0
        subtotal = 0.0

        for p in parsed["items"]:
            product_name = str(p["producto"])
            match = self.matcher.match(product_name) if self.matcher else None

            item = ProcessItem(
                producto=product_name,
                cantidad=p["cantidad"],
                unidad="UNIDAD",
                converted_qty=float(p["cantidad"]),
                converted_unit="UNIDAD",
            )

            if match:
                item.matched = True
                item.product_id = match.product_id
                item.producto_exacto = match.product_exacto
                item.precio = match.price
                item.score = match.score
                if match.price is not None:
                    item.total_price = match.price * p["cantidad"]
                    subtotal += item.total_price
                matched_count += 1
            else:
                unmatched_count += 1

            items.append(item)

        client_id = None
        metadata = parsed.get("metadata", {}) or {}
        if metadata and "cliente" in metadata and self.client_repo:
            client = await self.client_repo.search_by_name(metadata["cliente"])
            if client:
                client_id = client["id"]
                metadata["telefono"] = client["phone"]
                metadata["direccion"] = client["address"]
                metadata["ruc"] = client["document_id"]

        metadata_json = None
        if metadata:
            metadata_json = json.dumps(metadata)

        return ProcessResponse(
            items=items,
            total_items=len(items),
            subtotal=round(subtotal, 2),
            matched_count=matched_count,
            unmatched_count=unmatched_count,
            client_id=client_id,
            metadata_json=metadata_json,
        )

    async def create_quote(
        self,
        session: AsyncSession,
        data: QuoteCreate,
    ) -> QuoteResponse:
        client_uuid = None
        if data.client_id:
            try:
                client_uuid = uuid.UUID(data.client_id)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid client_id")

        quote_data = data.model_dump(exclude={"items", "client_id"})

        items_data = []
        for item in data.items:
            item_dict = item.model_dump()
            if item_dict.get("product_id"):
                try:
                    item_dict["product_id"] = uuid.UUID(item_dict["product_id"])
                except ValueError:
                    pass
            items_data.append(item_dict)

        quote_data["total_items"] = len(items_data)
        quote_data["subtotal"] = round(
            sum(i.get("total_price") or 0 for i in items_data), 2
        )
        quote_data["client_id"] = client_uuid
        quote_data["items"] = items_data

        created = await self.repository.create(session, quote_data)
        return QuoteResponse.model_validate(created)

    async def process_and_create(
        self,
        session: AsyncSession,
        text: str,
        quote_type: str = "cotizador_ips",
        client_id: str | None = None,
        metadata_json: str | None = None,
    ) -> QuoteResponse:
        process_result = await self.process_text(text)

        items_create = []
        for idx, item in enumerate(process_result.items):
            cqty = item.converted_qty if item.converted_qty is not None else float(item.cantidad)
            cunit = item.converted_unit if item.converted_unit is not None else item.unidad
            items_create.append(
                QuoteItemCreate(
                    raw_product=item.producto,
                    normalized_name=item.producto_exacto if item.matched else None,
                    product_id=item.product_id,
                    product_name=item.producto_exacto or item.producto,
                    requested_qty=item.cantidad,
                    requested_unit=item.unidad,
                    converted_qty=cqty,
                    converted_unit=cunit,
                    unit_price=item.precio,
                    total_price=item.total_price,
                    match_score=item.score,
                    sort_order=idx,
                )
            )

        create_data = QuoteCreate(
            raw_text=text,
            type=quote_type,
            items=items_create,
            client_id=client_id,
            metadata_json=metadata_json,
        )

        return await self.create_quote(session, create_data)

    async def create_from_process(
        self,
        session: AsyncSession,
        request: CreateFromProcessRequest,
    ) -> QuoteResponse:
        quote_type = "cotizador_ips"
        if request.mode == "nota":
            quote_type = "nota_excel"
        elif request.mode == "auto":
            has_client_keywords = any(
                kw in request.texto.lower()
                for kw in ["cliente:", "cliente ", "dni:", "dni ", "vendedor:", "vendedor "]
            )
            quote_type = "nota_excel" if has_client_keywords else "cotizador_ips"

        items_create = []
        for idx, item in enumerate(request.items):
            cqty = item.converted_qty if item.converted_qty is not None else float(item.cantidad)
            cunit = item.converted_unit if item.converted_unit is not None else item.unidad
            items_create.append(
                QuoteItemCreate(
                    raw_product=item.producto,
                    normalized_name=item.producto_exacto if item.matched else None,
                    product_id=item.product_id,
                    product_name=item.producto_exacto or item.producto,
                    requested_qty=item.cantidad,
                    requested_unit=item.unidad,
                    converted_qty=cqty,
                    converted_unit=cunit,
                    unit_price=item.precio,
                    total_price=item.total_price,
                    match_score=item.score,
                    sort_order=idx,
                )
            )

        create_data = QuoteCreate(
            raw_text=request.texto,
            type=quote_type,
            items=items_create,
            client_id=request.client_id,
            metadata_json=request.metadata_json,
        )
        return await self.create_quote(session, create_data)

    async def list_quotes(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 20,
        type_filter: str | None = None,
    ) -> QuoteListResponse:
        items, total = await self.repository.get_all(
            session, skip=skip, limit=limit, type_filter=type_filter
        )
        return QuoteListResponse(
            items=[QuoteResponse.model_validate(q) for q in items],
            total=total,
            page=(skip // limit) + 1 if limit > 0 else 1,
            size=limit,
        )

    async def get_quote(
        self, session: AsyncSession, id: uuid.UUID
    ) -> QuoteResponse:
        quote = await self.repository.get_by_id(session, id)
        if not quote:
            raise HTTPException(status_code=404, detail="Quote not found")
        return QuoteResponse.model_validate(quote)

    async def delete_quote(
        self, session: AsyncSession, id: uuid.UUID
    ) -> bool:
        result = await self.repository.delete(session, id)
        if not result:
            raise HTTPException(status_code=404, detail="Quote not found")
        return True

    async def export_quote(
        self, session: AsyncSession, id: uuid.UUID
    ) -> bytes:
        quote = await self.repository.get_by_id(session, id)
        if not quote:
            raise HTTPException(status_code=404, detail="Quote not found")

        items_data = []
        for item in quote.items:
            items_data.append({
                "raw_product": item.raw_product,
                "product_name": item.product_name or item.normalized_name,
                "requested_qty": item.requested_qty,
                "requested_unit": item.requested_unit,
                "converted_qty": item.converted_qty,
                "unit_price": item.unit_price,
                "total_price": item.total_price,
            })

        metadata = None
        if quote.metadata_json:
            try:
                metadata = json.loads(quote.metadata_json)
            except json.JSONDecodeError:
                metadata = None

        result = self.exporter.export(items_data, metadata)

        await session.execute(delete(QuoteItem))
        await session.execute(delete(Quote))
        await session.commit()

        return result
