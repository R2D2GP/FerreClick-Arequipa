import re
import uuid
from collections import defaultdict

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.docs_reader.models.document import Document


class DocumentRepository:
    """Data access layer for Document entities."""

    MAX_GAP = 50

    _NO_NOTE_SENTINEL = 10**12

    @staticmethod
    def _note_sort_key(doc: Document) -> tuple[int, str]:
        note = doc.note_number or ""
        m = re.match(r"(\d+)", note)
        return (int(m.group(1)) if m else DocumentRepository._NO_NOTE_SENTINEL, note)

    @staticmethod
    def _extract_number(note_number: str | None) -> int | None:
        if not note_number:
            return None
        m = re.match(r"(\d+)", note_number)
        return int(m.group(1)) if m else None

    @staticmethod
    def _parse_note_prefix(note_number: str) -> tuple[str, int, int] | None:
        """Extract (non-digit prefix, number, digit_width) from a note_number.

        Example: 'G-001' → ('G-', 1, 3)
                 '4551'  → ('', 4551, 4)
        """
        if not note_number:
            return None
        m = re.match(r"^(\D*)(\d+)", note_number)
        if not m:
            return None
        prefix, digits_str = m.group(1), m.group(2)
        return (prefix, int(digits_str), len(digits_str))

    @staticmethod
    def _format_missing(prefix: str, number: int, width: int) -> str:
        """Format a missing note number with its series prefix."""
        return f"{prefix}{str(number).zfill(width)}"

    @staticmethod
    def find_missing_notes(docs: list[Document]) -> list[str]:
        """Detect gaps within each series independently.

        A 'series' is identified by the non‑digit prefix of the note_number.
        Gaps wider than MAX_GAP are ignored.
        Returns prefixed missing numbers sorted lexicographically.
        """
        groups: dict[str, set[int]] = defaultdict(set)
        formats: dict[str, int] = {}

        for d in docs:
            parsed = DocumentRepository._parse_note_prefix(d.note_number or "")
            if parsed is None:
                continue
            prefix, number, width = parsed
            groups[prefix].add(number)
            if prefix not in formats or width > formats[prefix]:
                formats[prefix] = width

        missing: list[str] = []
        for prefix, numbers in groups.items():
            if len(numbers) < 2:
                continue
            width = formats[prefix]
            sorted_nums = sorted(numbers)
            for i in range(len(sorted_nums) - 1):
                diff = sorted_nums[i + 1] - sorted_nums[i]
                if 1 < diff <= DocumentRepository.MAX_GAP:
                    for n in range(sorted_nums[i] + 1, sorted_nums[i + 1]):
                        missing.append(
                            DocumentRepository._format_missing(prefix, n, width)
                        )

        return sorted(missing)

    async def get_by_id(
        self, session: AsyncSession, doc_id: uuid.UUID
    ) -> Document | None:
        """Get a single document by its UUID."""
        return await session.get(Document, doc_id)

    async def get_all(
        self,
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Document], int]:
        """Get paginated list of active documents ordered by note number."""
        query = select(Document).where(Document.is_active)

        count_q = select(func.count()).select_from(query.subquery())
        total_result = await session.execute(count_q)
        total = total_result.scalar_one()

        result = await session.execute(
            query.order_by(Document.created_at.desc())
        )
        items = list(result.scalars().all())
        items.sort(key=self._note_sort_key)

        return items[skip:skip + limit] if limit else items, total

    async def get_pending(
        self, session: AsyncSession
    ) -> list[Document]:
        """Get all documents with status 'pending'."""
        stmt = (
            select(Document)
            .where(Document.is_active, Document.status == "pending")
            .order_by(Document.created_at)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_processed(
        self, session: AsyncSession
    ) -> list[Document]:
        """Get all processed active documents for export, ordered by note number."""
        stmt = (
            select(Document)
            .where(
                Document.is_active,
                Document.status.in_(["processed", "duplicate"]),
            )
        )
        result = await session.execute(stmt)
        items = list(result.scalars().all())
        items.sort(key=self._note_sort_key)
        return items

    async def create(
        self, session: AsyncSession, data: dict
    ) -> Document:
        """Create a new document record."""
        document = Document(**data)
        session.add(document)
        await session.commit()
        await session.refresh(document)
        return document

    async def update(
        self, session: AsyncSession, doc_id: uuid.UUID, data: dict
    ) -> Document | None:
        """Update an existing document's fields."""
        document = await self.get_by_id(session, doc_id)
        if not document:
            return None
        for key, value in data.items():
            setattr(document, key, value)
        await session.commit()
        await session.refresh(document)
        return document

    async def get_all_active(
        self, session: AsyncSession
    ) -> list[Document]:
        """Get all active documents without pagination."""
        stmt = select(Document).where(Document.is_active).order_by(Document.created_at.desc())
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def hard_delete_all(self, session: AsyncSession) -> int:
        stmt = delete(Document).where(Document.is_active)
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount

    async def soft_delete(
        self, session: AsyncSession, doc_id: uuid.UUID
    ) -> bool:
        """Soft-delete a document (set is_active=False)."""
        document = await self.get_by_id(session, doc_id)
        if not document:
            return False
        document.is_active = False
        await session.commit()
        return True
