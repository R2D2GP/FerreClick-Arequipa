import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.auth.models.machine import Machine


class MachineRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_hash(self, fingerprint_hash: str) -> Machine | None:
        stmt = select(Machine).where(
            Machine.fingerprint_hash == fingerprint_hash,
            Machine.is_active,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: uuid.UUID) -> Machine | None:
        stmt = select(Machine).where(
            Machine.user_id == user_id,
            Machine.is_active,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_count(self) -> int:
        stmt = select(func.count()).select_from(Machine).where(Machine.is_active)
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def create(self, machine: Machine) -> Machine:
        self.session.add(machine)
        await self.session.commit()
        await self.session.refresh(machine)
        return machine

    async def touch(self, machine: Machine) -> None:
        machine.last_seen_at = func.now()
        await self.session.commit()
