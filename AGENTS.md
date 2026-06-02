# AGENTS.md — Ferre Click

## Proyecto
- Sistema de gestión de ferretería. Rebuild completo de 5 apps desktop legacy a backend moderno.
- Todo el código nuevo va **fuera de `inicio/`** (en `sistema/` o subcarpetas paralelas).
- Lenguaje: Python 3.12+. Frontend: solo CustomTkinter (NO React, NO web).

## Stack
| Capa | Tecnología |
|------|-----------|
| Backend | FastAPI (async) |
| ORM | SQLAlchemy 2.0 + Alembic |
| DB | PostgreSQL 16 + pgvector |
| Cache / Colas | Redis (RQ) |
| Object Store | MinIO |
| Frontend | CustomTkinter + httpx |
| Auth | JWT (python-jose) + OAuth2 + bcrypt + fingerprint HW |
| Testing | pytest + pytest-asyncio + httpx |
| CI/CD | GitHub Actions (ruff, mypy, pytest) |
| Contenedores | Docker + docker-compose |

## Arquitectura
- API Gateway + microservicios: Auth, POS, Catalog, Quoting, Clients, Docs, Reports, Notification
- APIs versionadas: `/api/v1/...`
- Repository Pattern + Service Layer + DI (FastAPI `Depends`)
- JWT en header `Authorization: Bearer <token>`. Header obligatorio: `X-Machine-Fingerprint`
- Sin JWT → 401, sin rol → 403, máquina no autorizada → 403
- JWT expira 30 min, se renueva con refresh token

## Módulos
| Módulo | Acento | Qué hace |
|--------|--------|----------|
| Caja Tienda | Azul #1E4D7A | POS: ingresos/egresos, métodos de pago |
| Notas de entrega | Verde #1A6B4A | Cotizador IPS — Contador Bolsones + Nota a Excel (unificados) |
| Lector PDFs | Ámbar #6B5A1A | Extraer notas PDF a Excel |
| Código Barra | Marrón #A0522D | Facturas PDF → códigos de barra |
| Reportes | — | PDF/Excel configurables |

## Diseño (CustomTkinter)
- Modo oscuro, fondo #1A1D23, texto #ffffff. Cards #2b2b2b, sin sombras.
- Botones: Confirmar #2ECC71, Cancelar #E74C3C, Acción #1E4D7A, Peligro #B03A2E, Neutro #4D4D4D
- Tablas: header #333333, filas #1e1e1e/#252525, egresos #ff6666
- Referencia visual completa: `inicio/plans/02-guis-actuales.md`

### Patrón de navegación (Frame-switching)
- Una única raíz `App(ctk.CTk)` en `ui/main.py` — **nunca** se destruye.
- Cada pantalla es un `CTkFrame` que se intercambia en `App.container`.
- Navegación: `app.show_login()`, `app.show_dashboard()`, `app.show_catalog()`, etc.
- La raíz `App` mantiene el `ApiClient` + token JWT, accesible desde todos los frames.
- Los modales usan `CTkToplevel` (ej: `ProductForm`).
- NO crear nuevas ventanas `CTk` — provoca fugas de callbacks `after` de Tcl/Tk.

## Agentes (`.opencode/agents/`)
1. **planificador** — planea antes de codificar; usuario aprueba primero
2. **backend** — FastAPI, SQLAlchemy, routers, schemas Pydantic
3. **seguridad** — JWT, RBAC, rate limiting, bcrypt, fingerprint
4. **devops** — Docker, docker-compose, GitHub Actions
5. **customtkinter** — GUIs desktop, threading, httpx
6. **datos** — Alembic, migraciones, seeders, modelos
7. **testing** — pytest, mocks, coverage >80%
8. **llm** — OpenAI, embeddings, pgvector, RAG
9. **pdf** — pdfplumber, OCR, reportlab/fpdf2
10. **migracion** — refactors progresivos, compatibilidad legacy
11. **documentador** — actualiza `docs/avance.md` al finalizar tareas

Flujo: **planificador** → usuario aprueba → **agentes ejecutan** → **documentador** registra

## Roadmap
| Fase | Sem | Entrega |
|------|-----|---------|
| 0 — Fundación | 1-2 | Infra + Auth + Docker + CI/CD + Login UI |
| 1 — Catálogo | 1-2 | CRUD productos + pgvector + migrar Excels legacy |
| 2 — POS | 2 | Ingresos/egresos, métodos de pago, reportes |
| 3 — Cotizador | 2 | Normalización LLM, matching, colas |
| 4 — Documentos | 1-2 | PDFs async, OCR, MinIO |
| 5 — Reportes | 1 | PDF/Excel configurables, dashboard |
| 6 — QA/Deploy | 1-2 | Tests completos, monitoreo, producción |

## Reglas
- Solo CustomTkinter desktop (NO web, NO React)
- Excels legacy (`lista.xlsx`, `productos.xlsx`, `notas.xlsx`) se conservan como recursos
- Código legacy se reescribe desde cero
- Skills reutilizables: `inicio/plans/04-skills-reutilizables.md`
- Arquitectura detallada: `inicio/plans/05-arquitectura-objetivo.md`
