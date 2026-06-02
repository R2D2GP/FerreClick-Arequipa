"""Import clientes-final.xlsx directly into DB, bypassing the API."""
import os
import uuid

import pandas as pd
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

EXCEL_PATH = os.path.join(os.path.dirname(__file__), "..", "clientes-final.xlsx")
DB_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./ferreclick.db")


async def main():
    engine = create_async_engine(DB_URL, echo=False)
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    df = pd.read_excel(EXCEL_PATH)
    total = len(df)
    print(f"Loaded {total} records from {EXCEL_PATH}")

    async with session_maker() as session:
        result = await session.execute(text("SELECT COUNT(*) FROM clients"))
        existing = result.scalar()
        print(f"Existing clients in DB: {existing}")

        used_document_ids = set()
        if existing > 0:
            r = await session.execute(text("SELECT document_id FROM clients WHERE document_id IS NOT NULL"))
            used_document_ids = {row[0] for row in r.fetchall()}

        created = 0
        skipped = 0
        dup_doc = 0
        for _, row in df.iterrows():
            legacy_id = str(row.get("COD", "")).strip() if pd.notna(row.get("COD")) else None
            name = str(row.get("Señor(es)", "")).strip() if pd.notna(row.get("Señor(es)")) else ""
            if not name:
                skipped += 1
                continue

            if legacy_id:
                chk = await session.execute(
                    text("SELECT id FROM clients WHERE legacy_id = :lid"),
                    {"lid": legacy_id},
                )
                if chk.fetchone():
                    skipped += 1
                    continue

            phone = str(row.get("Teléfono", "")).strip() if pd.notna(row.get("Teléfono")) else None
            if phone and phone.strip() == "-------":
                phone = None
            document_id = str(row.get("RUC / DNI", "")).strip() if pd.notna(row.get("RUC / DNI")) else None
            if document_id and document_id.strip() == "-------":
                document_id = None
            if document_id and document_id in used_document_ids:
                dup_doc += 1
                document_id = None
            address = str(row.get("Dirección", "")).strip() if pd.notna(row.get("Dirección")) else None

            client_id = str(uuid.uuid4())
            await session.execute(
                text(
                    "INSERT INTO clients (id, name, legacy_id, document_id, phone, address, is_active) "
                    "VALUES (:id, :name, :legacy_id, :document_id, :phone, :address, 1)"
                ),
                {
                    "id": client_id,
                    "name": name,
                    "legacy_id": legacy_id,
                    "document_id": document_id,
                    "phone": phone,
                    "address": address,
                },
            )
            if document_id:
                used_document_ids.add(document_id)
            created += 1

        await session.commit()
        print(f"Created: {created}, Skipped: {skipped}, Dup-doc cleared: {dup_doc}")

        result = await session.execute(text("SELECT COUNT(*) FROM clients"))
        final = result.scalar()
        print(f"Total clients in DB now: {final}")

    await engine.dispose()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
