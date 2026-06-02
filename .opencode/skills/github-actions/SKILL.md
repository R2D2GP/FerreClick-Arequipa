---
name: github-actions
description: Pipelines CI/CD para Ferre Click con GitHub Actions. Use cuando necesite configurar lint (ruff), type-check (mypy), test (pytest), build y deploy de los servicios.
---

# github-actions

Skill para CI/CD con GitHub Actions.

## Workflow base (lint + test)
```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  quality:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_DB: ferreclick_test
          POSTGRES_USER: ferre
          POSTGRES_PASSWORD: testpass
        ports:
          - 5432:5432

    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install ruff mypy pytest pytest-asyncio pytest-cov httpx

      - name: Lint (ruff)
        run: ruff check .

      - name: Type check (mypy)
        run: mypy .

      - name: Test (pytest)
        run: pytest --cov=services --cov-report=term-missing
        env:
          DATABASE_URL: postgresql+asyncpg://ferre:testpass@localhost/ferreclick_test
```

## Buenas prácticas
- Ruff para lint (rápido, estricto por defecto)
- Mypy para type checking estricto
- pytest con coverage mínimo 80%
- Servicios de base de datos en CI via `services` (no Docker-in-Docker)
- Cache de dependencias pip para acelerar

## Herramientas
```bash
# Local
ruff check .                    # Lint
ruff format .                   # Formato
mypy .                          # Type check
pytest --cov=services           # Test + coverage
```

## Agentes que usan esta skill
- devops

## Referencias
- `inicio/plans/06-roadmap-fases.md` (Fase 6 QA/Deploy)
