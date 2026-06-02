---
name: python-sqlalchemy
description: Modelos ORM SQLAlchemy 2.0 para Ferre Click. Use cuando necesite definir modelos de datos, relaciones, consultas async, session management, connection pooling, o composite keys.
---

# python-sqlalchemy

Skill para modelos ORM SQLAlchemy 2.0 con PostgreSQL async.

## Configuración base
```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/dbname"

engine = create_async_engine(DATABASE_URL, echo=False, pool_size=5, max_overflow=10)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass
```

## Modelo base con timestamps
```python
from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
```

## Ejemplo de modelo
```python
import uuid
from sqlalchemy import String, Numeric, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), index=True)
    sku: Mapped[str] = mapped_column(String(50), unique=True)
    price: Mapped[float] = mapped_column(Numeric(10, 2))
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("categories.id"))
    is_active: Mapped[bool] = mapped_column(default=True)

    category = relationship("Category", back_populates="products")
```

## Session management (async)
```python
from fastapi import Depends

async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session

# En endpoints
@app.get("/products")
async def list_products(session: AsyncSession = Depends(get_session)):
    ...
```

## Buenas prácticas
- IDs como UUID por defecto
- Timestamps created_at/updated_at en todas las tablas
- Soft delete (is_active) en lugar de borrado físico
- Índices en columnas de búsqueda frecuente
- Async en todas las operaciones
- Usar `selectinload` para relaciones (evita N+1)

## Agentes que usan esta skill
- backend
- datos
- seguridad

## Referencias
- Arquitectura de datos: `inicio/plans/05-arquitectura-objetivo.md`
