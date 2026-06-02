import uuid
from datetime import date

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from services.pos.models.movement import Movement, Payment


class MovementRepository:
    async def get_by_id(
        self, session: AsyncSession, id: uuid.UUID
    ) -> Movement | None:
        stmt = (
            select(Movement)
            .options(selectinload(Movement.payments))
            .where(Movement.id == id)
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        date_from: date | None = None,
        date_to: date | None = None,
        type_filter: str | None = None,
        query: str | None = None,
    ) -> tuple[list[Movement], int]:
        q = select(Movement).options(selectinload(Movement.payments)).where(Movement.is_active)

        if date_from:
            q = q.where(Movement.date >= date_from)
        if date_to:
            q = q.where(Movement.date <= date_to)
        if type_filter:
            q = q.where(Movement.type == type_filter)
        if query:
            q = q.where(Movement.concept.ilike(f"%{query}%"))

        count_q = select(func.count()).select_from(q.subquery())
        total_result = await session.execute(count_q)
        total = total_result.scalar_one()

        result = await session.execute(
            q.offset(skip).limit(limit).order_by(Movement.date.desc(), Movement.sort_order)
        )
        items = list(result.scalars().all())
        return items, total

    async def get_grouped(
        self,
        session: AsyncSession,
        date_from: date | None = None,
        date_to: date | None = None,
        type_filter: str | None = None,
    ) -> list[tuple[str, date, list[Movement]]]:
        q = select(Movement).options(selectinload(Movement.payments)).where(Movement.is_active)

        if date_from:
            q = q.where(Movement.date >= date_from)
        if date_to:
            q = q.where(Movement.date <= date_to)
        if type_filter:
            q = q.where(Movement.type == type_filter)

        q = q.order_by(Movement.date.desc(), Movement.sort_order)
        result = await session.execute(q)
        items = list(result.scalars().all())

        groups: dict[str, dict] = {}
        for m in items:
            gid = m.date_group_id
            if gid not in groups:
                groups[gid] = {"date_group_id": gid, "date": m.date, "items": []}
            groups[gid]["items"].append(m)

        sorted_groups = sorted(groups.values(), key=lambda g: g["date"], reverse=True)
        return [(g["date_group_id"], g["date"], g["items"]) for g in sorted_groups]

    async def create(
        self, session: AsyncSession, movement: Movement
    ) -> Movement:
        session.add(movement)
        await session.commit()
        await session.refresh(movement)
        # Load payments after refresh
        stmt = (
            select(Movement)
            .options(selectinload(Movement.payments))
            .where(Movement.id == movement.id)
        )
        result = await session.execute(stmt)
        return result.scalar_one()

    async def update(
        self, session: AsyncSession, id: uuid.UUID, data: dict
    ) -> Movement | None:
        movement = await self.get_by_id(session, id)
        if not movement:
            return None
        for key, value in data.items():
            if key != "payments":
                setattr(movement, key, value)
        if "payments" in data:
            movement.payments.clear()
            for p_data in data["payments"]:
                payment = Payment(
                    movement_id=id,
                    method=p_data["method"],
                    amount=p_data["amount"],
                    sort_index=p_data.get("sort_index", 0),
                )
                movement.payments.append(payment)
        await session.commit()
        return await self.get_by_id(session, id)

    async def soft_delete(
        self, session: AsyncSession, id: uuid.UUID
    ) -> bool:
        movement = await session.get(Movement, id)
        if not movement:
            return False
        movement.is_active = False
        await session.commit()
        return True

    async def soft_delete_date_group(
        self, session: AsyncSession, date_group_id: str
    ) -> int:
        stmt = (
            update(Movement)
            .where(Movement.date_group_id == date_group_id)
            .values(is_active=False)
        )
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount

    async def reorder(
        self, session: AsyncSession, id: uuid.UUID, new_order: int
    ) -> Movement | None:
        movement = await self.get_by_id(session, id)
        if not movement:
            return None

        items = await session.execute(
            select(Movement)
            .where(Movement.is_active, Movement.date_group_id == movement.date_group_id)
            .order_by(Movement.sort_order, Movement.created_at)
        )
        all_items = list(items.scalars().all())

        current_idx = next(i for i, m in enumerate(all_items) if m.id == id)
        m = all_items.pop(current_idx)
        all_items.insert(new_order, m)

        for idx, m in enumerate(all_items):
            m.sort_order = idx
        await session.commit()

        return await self.get_by_id(session, id)

    async def get_report(
        self,
        session: AsyncSession,
        date_from: date,
        date_to: date,
    ) -> tuple[list[Movement], float, float]:
        q = (
            select(Movement)
            .options(selectinload(Movement.payments))
            .where(
                Movement.is_active,
                Movement.date >= date_from,
                Movement.date <= date_to,
            )
            .order_by(Movement.date, Movement.sort_order)
        )
        result = await session.execute(q)
        items = list(result.scalars().all())

        total_income = sum(m.total for m in items if m.type == "income")
        total_expense = sum(m.total for m in items if m.type == "expense")
        return items, total_income, total_expense

    async def get_max_sort_order(
        self, session: AsyncSession, date_group_id: str
    ) -> int:
        stmt = (
            select(func.max(Movement.sort_order))
            .where(
                Movement.is_active,
                Movement.date_group_id == date_group_id,
            )
        )
        result = await session.execute(stmt)
        max_order = result.scalar_one()
        return max_order if max_order is not None else -1

    async def update_sort_order(
        self, session: AsyncSession, date_group_id: str
    ) -> None:
        items = await session.execute(
            select(Movement)
            .where(
                Movement.is_active,
                Movement.date_group_id == date_group_id,
            )
            .order_by(Movement.sort_order, Movement.created_at)
        )
        for idx, mov in enumerate(items.scalars().all()):
            mov.sort_order = idx
        await session.commit()
