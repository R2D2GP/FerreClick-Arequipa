from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from services.docs_reader.models.vendor import VendorMapping


class VendorRepository:
    async def get_all(self, session: AsyncSession) -> list[VendorMapping]:
        stmt = (
            select(VendorMapping)
            .where(VendorMapping.is_active)
            .order_by(VendorMapping.code)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_code(
        self, session: AsyncSession, code: str
    ) -> VendorMapping | None:
        stmt = select(VendorMapping).where(
            VendorMapping.is_active, VendorMapping.code == code
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self, session: AsyncSession, data: dict
    ) -> VendorMapping:
        vendor = VendorMapping(**data)
        session.add(vendor)
        await session.commit()
        await session.refresh(vendor)
        return vendor

    async def update(
        self, session: AsyncSession, code: str, data: dict
    ) -> VendorMapping | None:
        vendor = await self.get_by_code(session, code)
        if not vendor:
            return None
        for key, value in data.items():
            setattr(vendor, key, value)
        await session.commit()
        await session.refresh(vendor)
        return vendor

    async def soft_delete(
        self, session: AsyncSession, code: str
    ) -> bool:
        vendor = await self.get_by_code(session, code)
        if not vendor:
            return False
        vendor.is_active = False
        await session.commit()
        return True

    async def get_active_map(
        self, session: AsyncSession
    ) -> dict[str, dict]:
        vendors = await self.get_all(session)
        return {
            v.code: {"name": v.name, "zone": v.zone}
            for v in vendors
        }
