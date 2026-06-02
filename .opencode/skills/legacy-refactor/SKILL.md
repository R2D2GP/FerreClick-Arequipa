---
name: legacy-refactor
description: Estrategias de migración legacy para Ferre Click. Use cuando necesite analizar código heredado, planificar refactors progresivos, implementar capas de compatibilidad, o migrar datos desde Excel/JSON a PostgreSQL.
---

# legacy-refactor

Skill para estrategias de migración de sistemas legacy.

## Estrategias

### Strangler Fig
Reemplazar funcionalidad gradualmente mientras el sistema antiguo sigue funcionando:
1. Identificar endpoints/features del legacy
2. Implementar versión nueva en paralelo
3. Redirigir tráfico gradualmente al nuevo
4. Eliminar código legacy cuando ya no se use

### Anti-Corruption Layer (ACL)
Capa de traducción entre el sistema legacy y el nuevo:
```python
class LegacyProductAdapter:
    def __init__(self, excel_path: str):
        self.excel_path = excel_path

    def to_new_model(self, row: dict) -> dict:
        return {
            "name": row.get("PRODUCTO", "").strip(),
            "sku": row.get("CODIGO", "").strip(),
            "price": float(row.get("PRECIO", 0)),
            "category": row.get("CATEGORIA", "").strip(),
        }
```

### Feature Flags
Activar/desactivar funcionalidades nuevas sin desplegar código legacy:
```python
from enum import Enum

class FeatureFlag(Enum):
    NEW_CATALOG = "new_catalog"
    NEW_POS = "new_pos"

def is_enabled(flag: FeatureFlag, user: str) -> bool:
    # Consultar tabla de feature flags en DB
    pass
```

## Contexto Ferre Click
- No hay código legacy en el repo (solo documentación en `inicio/`)
- Los Excels legacy (`lista.xlsx`, `productos.xlsx`, `notas.xlsx`) se conservan como recursos
- El código legacy se reescribe desde cero (no heredar nombres viejos)
- Conservar el diseño visual de las GUIs (referencia en `02-guis-actuales.md`)
- Migrar datos: JSON/Excel → PostgreSQL

## Agentes que usan esta skill
- migracion
- backend

## Referencias
- `inicio/idea.md` (detalle de cada módulo legacy)
- `inicio/plans/02-guis-actuales.md`
