# Roadmap de Rebuild — Fases

> Duración estimada: 11-16 semanas con 1-2 developers.

---

## Fase 0 — Fundación (1-2 semanas)

**Objetivo:** Setup del proyecto moderno.

- Crear monorepo con estructura de servicios
- Docker + docker-compose (PostgreSQL, Redis, MinIO)
- CI/CD: GitHub Actions (ruff, mypy, pytest)
- Servicio base FastAPI con health checks, logging, error handling
- Auth Service: JWT, registro, login, refresh tokens, roles
- Pre-commit hooks + Makefile
- Cliente CustomTkinter base: ventana, login, dashboard con módulos

**Agentes:** devops, backend, seguridad, customtkinter

---

## Fase 1 — Catálogo de Productos (1-2 semanas)

**Objetivo:** Unificar los catálogos actuales en un servicio con base de datos.

- Catalog Service: CRUD de productos
- Unificar `lista.xlsx` + `productos.xlsx` en PostgreSQL
- Migración de datos legacy
- API REST `/api/v1/products` con filtros, paginación
- Búsqueda semántica con pgvector
- Seeders con datos existentes
- Cliente CustomTkinter: gestión de productos (listar, crear, editar, buscar)

**Agentes:** backend, datos, llm, testing, customtkinter

---

## Fase 2 — POS / Caja Tienda (2 semanas)

**Objetivo:** Reemplazar la aplicación POS actual con servicio backend + cliente desktop.

- POS Service: ingresos/egresos, métodos de pago
- Migrar datos desde JSON a PostgreSQL con transacciones
- Clients Service: CRUD de clientes
- API REST `/api/v1/movements`, `/api/v1/clients`
- Reportes básicos (PDF/Excel)
- Cliente CustomTkinter: movimientos, modales, reportes (conservando diseño actual)

**Agentes:** backend, datos, customtkinter, testing, pdf

---

## Fase 3 — Cotizador Unificado (2 semanas)

**Objetivo:** Fusionar Contador Bolsones + Nota a Excel en un solo servicio.

- Quoting Service: normalización LLM + matching de productos
- Migrar prompt de normalización a base de datos/config
- Integrar pgvector para búsqueda semántica (reemplazar Pinecone)
- Pipeline de cotización con colas para procesos async
- Control de costos de API por usuario
- Cliente CustomTkinter: chat-style, resultados, exportación a Excel

**Agentes:** backend, llm, customtkinter, testing, migracion

---

## Fase 4 — Documentos / PDFs (1-2 semanas)

**Objetivo:** Unificar procesamiento de PDFs en un servicio async.

- Docs Service: extracción de PDFs con cola de procesamiento
- OCR para PDFs escaneados
- Almacenamiento de archivos en MinIO
- Lógica de vendedores y zonas configurable desde base de datos
- Exportación a Excel
- Cliente CustomTkinter: carga de PDFs, log coloreado, resultados

**Agentes:** backend, pdf, customtkinter, testing, migracion

---

## Fase 5 — Reportes Avanzados (1 semana)

**Objetivo:** Sistema de reportes configurable.

- Reports Service: generación PDF/Excel/CSV
- Reportes predefinidos: caja diaria, mensual, por vendedor
- Dashboard con métricas
- Exportación programada

**Agentes:** backend, pdf, customtkinter, testing

---

## Fase 6 — QA + Observabilidad + Deploy (1-2 semanas)

**Objetivo:** Puesta en producción robusta.

- Tests de integración completos
- Prometheus + Grafana para métricas
- Loki para logs centralizados
- Documentación técnica y de usuario
- Deploy en servidor productivo
- Pruebas de carga y escalabilidad

**Agentes:** devops, testing, seguridad, backend

---

## Resumen Temporal

| Fase | Duración | Depende de | Entregable principal |
|------|----------|-----------|-------------------|
| Fase 0 — Fundación | 1-2 sem | — | Infraestructura + Auth |
| Fase 1 — Catálogo | 1-2 sem | Fase 0 | API productos + UI gestión |
| Fase 2 — POS | 2 sem | Fase 1 | POS funcional completo |
| Fase 3 — Cotizador | 2 sem | Fase 1 | Cotizador IA unificado |
| Fase 4 — Documentos | 1-2 sem | Fase 0 | Procesador PDFs async |
| Fase 5 — Reportes | 1 sem | Fase 2 | Reportes configurables |
| Fase 6 — QA/Deploy | 1-2 sem | Todas | Sistema en producción |
| **Total** | **11-16 sem** | | |
