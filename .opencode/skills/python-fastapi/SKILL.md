---
name: python-fastapi
description: Scaffolding de servicios FastAPI para Ferre Click. Use cuando necesite crear un nuevo microservicio, routers CRUD, middlewares, exception handlers, health checks, o configurar versionado de API.
---

# python-fastapi

Skill para scaffolding de microservicios FastAPI.

## Estructura base de un servicio
```
services/<service>/
  __init__.py
  main.py           # FastAPI app, lifespan, middlewares
  config.py         # Settings (pydantic-settings)
  models.py         # SQLAlchemy models
  schemas.py        # Pydantic schemas
  dependencies.py   # FastAPI Depends
  exceptions.py     # Custom exceptions
  repositories/     # Data access layer
    __init__.py
    base.py
    <entity>.py
  services/         # Business logic layer
    __init__.py
    <entity>.py
  routers/          # API endpoints
    __init__.py
    <entity>.py
  tests/            # Tests
    conftest.py
    test_<entity>.py
```

## main.py template
```python
from fastapi import FastAPI
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup: init DB pool, cache, etc.
    yield
    # shutdown: close connections

app = FastAPI(
    title="Ferre Click - <Service>",
    version="1.0.0",
    lifespan=lifespan,
)

# Middlewares
app.add_middleware(...)

# Routers
app.include_router(<router>, prefix="/api/v1/<resource>")

# Exception handlers
@app.exception_handler(...)
async def custom_handler(request, exc):
    ...

# Health checks
@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/ready")
async def ready():
    return {"status": "ready"}
```

## Convenciones
- APIs versionadas: `/api/v1/<service>/<resource>`
- Endpoints RESTful: GET, POST, PUT, DELETE, PATCH
- Schemas Pydantic v2 con `model_config = ConfigDict(from_attributes=True)`
- Dependency Injection via `Depends()` de FastAPI
- Errores con HTTPException o custom exceptions manejadas globalmente
- Tipado estricto en todos los endpoints

## Agentes que usan esta skill
- backend
- migracion

## Referencias
- Arquitectura: `inicio/plans/05-arquitectura-objetivo.md`
