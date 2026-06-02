# Agentes de Desarrollo

> Estos agentes asistirán en la construcción del nuevo sistema. No son funciones del negocio,
> son asistentes de desarrollo con expertise específico.

---

| Agente | Rol | Responsabilidades |
|--------|-----|------------------|
| **agente-customtkinter** | Especialista CustomTkinter | Crear GUIs desktop que consumen APIs REST. Diseñar ventanas, frames, modales, tablas, entradas. Seguir la línea gráfica unificada (ver `02-guis-actuales.md`). Manejar threading para no bloquear la UI. |
| **agente-backend** | Arquitecto Backend | Microservicios FastAPI, modelos SQLAlchemy, routers, schemas Pydantic, inyección de dependencias, patrones Repository/Service, manejo de errores, middlewares, health checks. |
| **agente-datos** | Ingeniero de Datos | Migraciones Alembic, seeders, modelos relacionales, índices, consultas optimizadas, integridad referencial, relaciones entre tablas. |
| **agente-devops** | DevOps / Infra | Docker multi-stage, docker-compose (PostgreSQL, Redis, MinIO), GitHub Actions (lint/test/deploy), monitoreo. |
| **agente-testing** | QA Engineer | Tests unitarios (pytest), tests de integración (pytest-asyncio, HTTPX), mocks/fixtures, coverage >80%. |
| **agente-seguridad** | Security Engineer | JWT/OAuth2, RBAC, rate limiting, bcrypt, validación sanitizada de inputs, protección de endpoints. |
| **agente-llm** | Integración IA | Clientes OpenAI/Anthropic con retry+fallback+cache, prompt engineering, embeddings, pgvector, RAG. |
| **agente-pdf** | Procesamiento Documentos | Extracción con pdfplumber, OCR, generación de PDFs con reportlab/fpdf2, clasificación de documentos. |
| **agente-migracion** | Migración Legacy | Análisis de código heredado, wrapping de lógica legacy, refactors progresivos, compatibilidad hacia atrás. |
| **agente-planificador** | Arquitecto de Soluciones | Antes de cada fase/tarea, genera un documento detallado con: objetivos, alcance, cambios específicos, archivos a modificar/crear, riesgos y dependencias. El usuario revisa y aprueba o solicita correcciones antes de que cualquier otro agente toque código. |
| **agente-documentador** | Documentador Técnico | Al finalizar cada tarea/fase, actualiza `docs/avance.md` registrando: qué se implementó, archivos creados/modificados, decisiones técnicas, problemas encontrados y soluciones, y estado actual del sistema. |
