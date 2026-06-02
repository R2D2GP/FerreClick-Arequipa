# Arquitectura Objetivo

> Sistema backend distribuido con clientes desktop CustomTkinter consumiendo APIs REST.

---

## Diagrama General

```
┌──────────────────────────────────────────────────────────────────┐
│                        CLIENTES DESKTOP                          │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐  │
│  │  POS App   │  │  Cotizador │  │  Lector    │  │  Gestor   │  │
│  │CustomTkinter│  │CustomTkinter│  │  PDFs App  │  │  Catálogo │  │
│  │            │  │            │  │CustomTkinter│  │CustomTkinter│  │
│  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  │
│        └───────────────┴───────────────┴───────────────┘          │
│                           │ HTTPS                                │
│                    JWT en Header                                  │
├───────────────────────────┴──────────────────────────────────────┤
│                      API GATEWAY                                  │
│               (autenticación + rate limiting + ruteo)             │
├─────┬────────┬────────┬────────┬────────┬────────┬──────────────┤
│Auth │  POS   │ Quoting│Catalog │  Docs  │Reports │ Notification │
│Svc  │  Svc   │  Svc   │  Svc   │  Svc   │  Svc   │     Svc      │
├─────┴────────┴────────┴────────┴────────┴────────┴──────────────┤
│                    Message Broker (RabbitMQ/Redis)                │
│                     Colas: cotizaciones, pdfs, emails            │
├──────────────────────────────────────────────────────────────────┤
│         PostgreSQL (principal) + Redis (cache/sesiones)          │
├──────────────────────────────────────────────────────────────────┤
│    Vector DB (pgvector)    │    Object Store (MinIO/S3)          │
├──────────────────────────────────────────────────────────────────┤
│    Prometheus + Grafana    │    Loki + Jaeger                    │
└──────────────────────────────────────────────────────────────────┘
```

---

## Servicios

| Servicio | Responsabilidad | Base de Datos | Comunicación |
|----------|----------------|---------------|-------------|
| **Auth Service** | Login, registro, JWT, roles, refresh tokens | PostgreSQL | Síncrona (REST) |
| **API Gateway** | Punto único de entrada, validar JWT, ruteo por servicio | — | Síncrona (REST) |
| **POS Service** | Ingresos/egresos, métodos de pago, cierres de caja | PostgreSQL | Síncrona + Eventos |
| **Catalog Service** | CRUD productos, precios, códigos de barra, búsqueda difusa | PostgreSQL + pgvector | Síncrona |
| **Quoting Service** | Normalización LLM, matching de productos, cotizaciones | PostgreSQL + pgvector | Síncrona + Cola |
| **Clients Service** | CRUD clientes, búsqueda semántica, historial | PostgreSQL + pgvector | Síncrona |
| **Docs Service** | Procesamiento PDFs, OCR, clasificación, exportación | PostgreSQL + MinIO | Cola (async) |
| **Reports Service** | Reportes PDF/Excel, dashboards | PostgreSQL | Síncrona + Cola |
| **Notification Service** | Emails, notificaciones internas | PostgreSQL | Cola (async) |

---

## Stack Tecnológico

| Capa | Tecnología | Justificación |
|------|-----------|--------------|
| Backend | Python 3.12+ / FastAPI | Async nativo, type hints, OpenAPI auto |
| API Gateway | Traefik o FastAPI middleware | Auto SSL, rate limiting, ruteo |
| Base de datos | PostgreSQL 16 | JSONB, madurez, pgvector integrado |
| Cache / Sesiones | Redis | Rate limiting, colas (RQ) |
| Vector DB | pgvector (extensión PostgreSQL) | Misma DB que datos, sin dependencia externa |
| Object Storage | MinIO | PDFs, imágenes, reportes generados |
| Colas | Redis RQ o RabbitMQ | Procesamiento async de tareas pesadas |
| Frontend Desktop | CustomTkinter | Cliente HTTP hacia la API, interfaz nativa |
| ORM | SQLAlchemy 2.0 + Alembic | Async, migraciones, type hints |
| Testing | pytest + pytest-asyncio | Unitario e integración |
| CI/CD | GitHub Actions | Lint, test, build, deploy |
| Contenedores | Docker + docker-compose | Entorno reproducible |
| Observabilidad | Prometheus + Grafana + Loki + Jaeger | Métricas, logs, traces |
| Auth | JWT (python-jose) + OAuth2 + bcrypt | Estándar, seguro, roles |

---

## Flujo de una Operación Típica

```
Cliente Desktop (CustomTkinter)
  │
  │ 1. Usuario hace login
  │    POST /api/v1/auth/login
  │    → recibe JWT (access + refresh)
  │
  │ 2. Usuario abre POS → GET /api/v1/pos/movements
  │    Header: Authorization: Bearer <token>
  │    → API Gateway valida JWT
  │    → POS Service consulta PostgreSQL
  │    → devuelve JSON con movimientos
  │
  │ 3. Usuario crea ingreso → POST /api/v1/pos/movements
  │    Header: Authorization: Bearer <token>
  │    Body: { type, concept, payments, total }
  │    → POS Service valida, persiste en PostgreSQL
  │    → emite evento "movement.created"
  │    → Reports Service escucha y actualiza cache
  │
  │ 4. Usuario solicita reporte → GET /api/v1/reports/pdf
  │    → Reports Service genera PDF
  │    → devuelve archivo binario
```

---

## Buenas Prácticas

- **Repository Pattern** para capa de datos
- **Service Layer** para lógica de negocio
- **Dependency Injection** con FastAPI `Depends`
- **DTOs / Schemas** con Pydantic v2
- **Migrations** con Alembic (evolutivas y rollback)
- **API Versioning** (`/api/v1/...`)
- **Health Checks** (`/health`, `/ready`)
- **Structured Logging** con structlog o loguru
- **Correlation IDs** en cada request
- **OpenAPI / Swagger** para documentación viva
- **Pre-commit hooks** (ruff, mypy, black)

---

## Bloqueo por Máquina (Fingerprint Hardware)

**Estrategia:** Multicomponente con regla **2 de 3**.

### Componentes del Fingerprint
- MAC address (adaptador de red activo)
- Serial Number del disco duro
- Serial Number de la placa madre

### Reglas
- Se requieren al menos **2 de 3 componentes** coincidentes para autorizar
- Si solo 1 coincide → se rechaza (cambio de máquina)
- Límite de **3 máquinas activas** simultáneas en todo el sistema
- Para registrar una cuarta, un admin debe desactivar una existente
- El fingerprint se genera en el cliente y se registra desde el admin dashboard

### Tabla `machines`
```sql
CREATE TABLE machines (
    id UUID PRIMARY KEY,
    alias VARCHAR(50) NOT NULL,           -- ej: "PC Caja #1", "PC Gerencia"
    fingerprint_mac TEXT NOT NULL,
    fingerprint_disk TEXT NOT NULL,
    fingerprint_board TEXT NOT NULL,
    fingerprint_hash TEXT UNIQUE NOT NULL, -- SHA256 de los 3 ordenados
    is_active BOOLEAN DEFAULT TRUE,
    registered_at TIMESTAMP DEFAULT NOW(),
    last_seen_at TIMESTAMP
);
```

### Validación en cada request
- Header obligatorio: `X-Machine-Fingerprint`
- Auth Service verifica:
  1. ¿Fingerprint existe en `machines`?
  2. ¿`is_active = true`?
  3. ¿Al menos 2 de 3 componentes coinciden?
- Si falla → HTTP **403 "Máquina no autorizada"**
- La validación ocurre antes que la de credenciales (no llega ni a pedir password)

### Código Python (CustomTkinter)
```python
import wmi, hashlib, json

def get_machine_fingerprint() -> str:
    c = wmi.WMI()
    mac = c.Win32_NetworkAdapterConfiguration(IPEnabled=True)[0].MACAddress
    disk = c.Win32_DiskDrive()[0].SerialNumber
    board = c.Win32_BaseBoard()[0].SerialNumber
    raw = json.dumps(
        {"mac": mac, "disk": disk, "board": board},
        sort_keys=True
    )
    return hashlib.sha256(raw.encode()).hexdigest()
```
