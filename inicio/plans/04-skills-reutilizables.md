# Skills Reutilizables

> Habilidades que los agentes de desarrollo pueden cargar para tareas específicas.
> Cada skill encapsula conocimiento, patrones y referencias a código existente.

---

| Skill | Descripción | Lenguaje/Herramientas | Agentes que lo usan |
|-------|------------|----------------------|-------------------|
| **customtkinter-gui** | Creación de GUIs desktop: ventanas, frames, modales, tablas, entradas, botones. Cliente HTTP para consumir APIs REST desde CustomTkinter. Manejo de estado y threading seguro. | CustomTkinter, httpx, threading | customtkinter, backend |
| **python-fastapi** | Scaffolding de servicios: main.py, routers, dependencies, middlewares, exception handlers, health checks, versionado de API. | FastAPI, Pydantic, uvicorn | backend, migracion |
| **python-sqlalchemy** | Modelos ORM 2.0, relaciones, queries async, session management, Connection Pool, composite keys. | SQLAlchemy, asyncpg | backend, datos, seguridad |
| **python-alembic** | Creación y ejecución de migraciones, autogenerate, downgrade, branching, seeders. | Alembic | datos, backend |
| **python-testing** | Configuración pytest, conftest.py, fixtures, mocks, coverage, parametrize, tests de integración con HTTPX. | pytest, pytest-asyncio, pytest-cov | testing, todos |
| **docker-compose** | Servicios multi-contenedor, volúmenes, redes, healthchecks, env vars, secrets, perfiles. | Docker, docker-compose | devops, backend |
| **github-actions** | Pipelines CI/CD: lint (ruff), type-check (mypy), test (pytest), build, deploy. | GitHub Actions | devops |
| **llm-openai-client** | Cliente con retry exponencial, fallback, timeout, cache LRU, token counting, control de costos. | openai Python SDK | llm, backend |
| **auth-jwt-oauth2** | JWT creation/verification, refresh tokens, RBAC middleware, rate limiting, bcrypt password hashing. | python-jose, passlib, slowapi | seguridad, backend |
| **pdf-extraction** | Extracción estructurada con pdfplumber, tablas, regex patterns, fallback OCR (Tesseract). | pdfplumber, pytesseract | pdf, backend |
| **legacy-refactor** | Estrategias de migración: strangler fig, anti-corruption layer, feature flags, compat layer. | Python, wrappers | migracion, backend |
