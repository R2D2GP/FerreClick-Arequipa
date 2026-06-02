import uuid
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from services.pos.models.movement import Movement, Payment
from services.pos.repositories.movement import MovementRepository
from services.pos.schemas.movement import (
    EXPENSE_METHODS,
    INCOME_METHODS,
    MovementCreate,
    MovementGroup,
    MovementGroupedList,
    MovementList,
    MovementReorder,
    MovementReport,
    MovementResponse,
    MovementUpdate,
)


class MovementService:
    def __init__(self, repository: MovementRepository):
        self.repository = repository

    @staticmethod
    def _validate_payment_methods(type_: str, payments: list[dict]) -> None:
        allowed = INCOME_METHODS if type_ == "income" else EXPENSE_METHODS
        for p in payments:
            if p["method"] not in allowed and p["method"] not in INCOME_METHODS + EXPENSE_METHODS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Método de pago inválido '{p['method']}' para tipo '{type_}'",
                )

    @staticmethod
    def _compute_total(payments: list[dict]) -> float:
        return sum(p["amount"] if isinstance(p, dict) else p.amount for p in payments)

    @staticmethod
    def _make_date_group_id(d: date) -> str:
        return d.isoformat()

    async def list_movements(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        date_from: date | None = None,
        date_to: date | None = None,
        type_filter: str | None = None,
        query: str | None = None,
    ) -> MovementList:
        items, total = await self.repository.get_all(
            session, skip, limit, date_from, date_to, type_filter, query
        )
        page = (skip // limit) + 1 if limit > 0 else 1
        return MovementList(
            items=[MovementResponse.model_validate(m) for m in items],
            total=total,
            page=page,
            size=limit,
        )

    async def get_grouped(
        self,
        session: AsyncSession,
        date_from: date | None = None,
        date_to: date | None = None,
        type_filter: str | None = None,
    ) -> MovementGroupedList:
        raw = await self.repository.get_grouped(session, date_from, date_to, type_filter)
        groups = [
            MovementGroup(
                date=g_date,
                date_group_id=gid,
                items=[MovementResponse.model_validate(m) for m in items],
            )
            for gid, g_date, items in raw
        ]
        total_movements = sum(len(g.items) for g in groups)
        return MovementGroupedList(
            groups=groups,
            total_groups=len(groups),
            total_movements=total_movements,
        )

    async def get_movement(
        self, session: AsyncSession, id: uuid.UUID
    ) -> MovementResponse:
        movement = await self.repository.get_by_id(session, id)
        if not movement or not movement.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Movement not found",
            )
        return MovementResponse.model_validate(movement)

    async def create_movement(
        self, session: AsyncSession, data: MovementCreate
    ) -> MovementResponse:
        payment_dicts = [p.model_dump() for p in data.payments]
        self._validate_payment_methods(data.type, payment_dicts)
        total = self._compute_total(payment_dicts)

        client_uuid = None
        if data.client_id:
            try:
                client_uuid = uuid.UUID(data.client_id)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid client_id")

        date_group_id = self._make_date_group_id(data.date)

        max_order = await self.repository.get_max_sort_order(session, date_group_id)
        new_sort_order = max_order + 1

        movement = Movement(
            id=uuid.uuid4(),
            date=data.date,
            concept=data.concept,
            type=data.type,
            total=total,
            sort_order=new_sort_order,
            client_id=client_uuid,
            date_group_id=date_group_id,
        )

        for p in payment_dicts:
            payment = Payment(
                method=p["method"],
                amount=p["amount"],
                sort_index=p.get("sort_index", 0),
            )
            movement.payments.append(payment)

        created = await self.repository.create(session, movement)
        return MovementResponse.model_validate(created)

    async def update_movement(
        self,
        session: AsyncSession,
        id: uuid.UUID,
        data: MovementUpdate,
    ) -> MovementResponse:
        movement = await self.repository.get_by_id(session, id)
        if not movement:
            raise HTTPException(status_code=404, detail="Movement not found")
        if not movement.is_active:
            raise HTTPException(status_code=404, detail="Movement not found")

        update_data = data.model_dump(exclude_unset=True)

        if not update_data:
            raise HTTPException(status_code=400, detail="No fields to update")

        if "payments" in update_data:
            payment_dicts = [p.model_dump() for p in data.payments]
            self._validate_payment_methods(
                update_data.get("type", movement.type),
                payment_dicts,
            )
            update_data["payments"] = payment_dicts
            update_data["total"] = self._compute_total(payment_dicts)

        if "client_id" in update_data and update_data["client_id"]:
            try:
                update_data["client_id"] = uuid.UUID(update_data["client_id"])
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid client_id")
        elif "client_id" in update_data:
            update_data["client_id"] = None

        if "date" in update_data:
            parsed_date = date.fromisoformat(update_data["date"])
            update_data["date"] = parsed_date
            update_data["date_group_id"] = self._make_date_group_id(parsed_date)

        if "type" in update_data and "payments" not in update_data:
            self._validate_payment_methods(
                update_data["type"],
                [p.model_dump() for p in movement.payments],
            )

        updated = await self.repository.update(session, id, update_data)
        return MovementResponse.model_validate(updated)

    async def delete_movement(
        self, session: AsyncSession, id: uuid.UUID
    ) -> bool:
        result = await self.repository.soft_delete(session, id)
        if not result:
            raise HTTPException(status_code=404, detail="Movement not found")
        return True

    async def delete_date_group(
        self, session: AsyncSession, date_group_id: str
    ) -> int:
        count = await self.repository.soft_delete_date_group(session, date_group_id)
        if count == 0:
            raise HTTPException(status_code=404, detail="Date group not found")
        return count

    async def reorder_movement(
        self, session: AsyncSession, id: uuid.UUID, data: MovementReorder
    ) -> MovementResponse:
        movement = await self.repository.get_by_id(session, id)
        if not movement or not movement.is_active:
            raise HTTPException(status_code=404, detail="Movement not found")
        updated = await self.repository.reorder(session, id, data.new_order)
        return MovementResponse.model_validate(updated)

    async def get_report(
        self,
        session: AsyncSession,
        date_from: date,
        date_to: date,
    ) -> MovementReport:
        if date_from > date_to:
            raise HTTPException(status_code=400, detail="date_from must be before date_to")
        items, total_income, total_expense = await self.repository.get_report(
            session, date_from, date_to
        )
        return MovementReport(
            date_from=date_from,
            date_to=date_to,
            total_income=total_income,
            total_expense=total_expense,
            balance=total_income - total_expense,
            count=len(items),
            items=[MovementResponse.model_validate(m) for m in items],
        )
