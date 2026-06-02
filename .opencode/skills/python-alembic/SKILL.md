---
name: python-alembic
description: Migraciones de base de datos con Alembic para Ferre Click. Use cuando necesite crear o ejecutar migraciones, autogenerate, downgrade, branching, o seeders.
---

# python-alembic

Skill para migraciones de base de datos con Alembic.

## Configuración inicial
```python
# alembic/env.py
from sqlalchemy import create_engine
from your_service.models import Base

target_metadata = Base.metadata
```

## Comandos principales
```bash
# Inicializar Alembic
alembic init alembic

# Autogenerar migración
alembic revision --autogenerate -m "description"

# Ejecutar migraciones
alembic upgrade head

# Revertir una migración
alembic downgrade -1

# Ver estado
alembic current
alembic history
```

## Buenas prácticas
- Una migración por cambio lógico (no mezclar cambios no relacionados)
- Names descriptivos: `add_price_to_products`, `create_categories_table`
- Revisar el autogenerate antes de commit (no siempre capta todo)
- Usar `downgrade()` siempre que sea posible
- Seeders en scripts separados, no en migraciones

## Estructura de seeder
```python
# seeds/seed_products.py
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from your_service.models import Product

async def seed(session: AsyncSession):
    products = [
        Product(name="Codo IPS 1/2", sku="COD-001", price=2.50),
        Product(name="Tubo IPS 3/4", sku="TUB-045", price=15.00),
    ]
    session.add_all(products)
    await session.commit()

if __name__ == "__main__":
    asyncio.run(main())
```

## Agentes que usan esta skill
- datos
- backend

## Referencias
- `inicio/plans/05-arquitectura-objetivo.md`
