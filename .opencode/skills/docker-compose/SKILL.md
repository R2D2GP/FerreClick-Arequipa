---
name: docker-compose
description: Configuración Docker multi-contenedor para Ferre Click. Use cuando necesite definir servicios (PostgreSQL, Redis, MinIO), volúmenes, redes, healthchecks, variables de entorno, o perfiles de desarrollo/producción.
---

# docker-compose

Skill para configuración Docker multi-contenedor.

## docker-compose.yml base
```yaml
version: "3.9"

services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: ferreclick
      POSTGRES_USER: ferre
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ferre -d ferreclick"]
      interval: 5s
      timeout: 3s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redisdata:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s

  minio:
    image: minio/minio
    command: server /data --console-address ":9001"
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - miniodata:/data
    environment:
      MINIO_ROOT_USER: ${MINIO_USER}
      MINIO_ROOT_PASSWORD: ${MINIO_PASSWORD}

volumes:
  pgdata:
  redisdata:
  miniodata:
```

## Perfiles (dev vs prod)
```yaml
services:
  auth-service:
    build:
      context: ./services/auth
      dockerfile: Dockerfile
    profiles: ["dev", "prod"]

  # Servicios adicionales con el mismo patrón
```

## Buenas prácticas
- Variables de entorno via `.env` (nunca hardcodeadas)
- Red interna para servicios (no exponer DB/Redis públicamente)
- Healthchecks en todos los servicios
- Volúmenes nombrados para datos persistentes
- Perfiles docker-compose para separar dev/prod
- Multi-stage builds para imágenes pequeñas

## Agentes que usan esta skill
- devops
- backend

## Referencias
- `inicio/plans/05-arquitectura-objetivo.md`
- `inicio/plans/06-roadmap-fases.md` (Fase 0)
