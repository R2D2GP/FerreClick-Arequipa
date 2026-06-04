# Deploy y Empaquetado — Ferre Click

> Este documento registra las decisiones de arquitectura para producción.
> No forma parte del código fuente — es referencia para el deploy final.

---

## 1. Backend — Servidor Seguro

### Arquitectura objetivo

```
[Internet] → Traefik (443) → Auth Service (red interna)
                           → Catalog Service
                           → POS Service
                           → Quoting Service
                           → Docs Reader Service
                           → Docs Barcode Service
                           → Postgres, Redis, MinIO
```

### Proveedor VPS recomendado

| Proveedor | Plan mínimo | Costo | Notas |
|-----------|------------|:-----:|-------|
| **Hetzner** | CX22 (2 vCPU, 4 GB RAM) | ~€8/mes | Mejor relación calidad/precio |
| **DigitalOcean** | Basic (2 vCPU, 4 GB RAM) | ~$12/mes | Fácil de configurar |
| **Netcup** | RS 1000 (4 vCPU, 8 GB RAM) | ~€6/mes | Muy barato para lo que ofrece |

### Stack de producción

| Componente | Tecnología | Puerto expuesto |
|-----------|-----------|:--------------:|
| Reverse proxy | Traefik | **443** (HTTPS único) |
| Microservicios | 6× FastAPI | Solo red interna |
| Base de datos | PostgreSQL 16 | Solo red interna |
| Cache / Colas | Redis 7 | Solo red interna |
| Object storage | MinIO | Solo red interna |

### Traefik — TLS automático con Let's Encrypt

Traefik reemplaza la necesidad de exponer 6 puertos. Enruta por subdominio o path:

```
https://api.ferreclick.com/auth     → auth:8001/api/v1/auth
https://api.ferreclick.com/catalog  → catalog:8002/api/v1
https://api.ferreclick.com/pos      → pos:8003/api/v1
https://api.ferreclick.com/quoting  → quoting:8004/api/v1
https://api.ferreclick.com/docs     → docs-reader:8005/api/v1
https://api.ferreclick.com/barcode  → docs-barcode:8006/api/v1
```

Ventajas:
- Un solo puerto (443) expuesto al mundo
- Certificados TLS renovados automáticamente
- Rate limiting, IP whitelist, basic auth por endpoint
- Health checks automáticos

### Ejemplo — `traefik.yml` (archivo estático)

```yaml
entryPoints:
  web:
    address: ":80"
  websecure:
    address: ":443"

providers:
  docker:
    exposedByDefault: false
  file:
    filename: /etc/traefik/dynamic.yml

certificatesResolvers:
  letsencrypt:
    acme:
      email: admin@ferreclick.com
      storage: /acme.json
      httpChallenge:
        entryPoint: web
```

### Ejemplo — `dynamic.yml` (ruteo por servicio)

```yaml
http:
  routers:
    auth:
      rule: "Host(`api.ferreclick.com`) && PathPrefix(`/auth`)"
      service: auth
      tls:
        certResolver: letsencrypt
    catalog:
      rule: "Host(`api.ferreclick.com`) && PathPrefix(`/catalog`)"
      service: catalog
      tls:
        certResolver: letsencrypt
    # ... mismo patrón para pos, quoting, docs, barcode

  services:
    auth:
      loadBalancer:
        servers:
          - url: "http://auth:8001"
    catalog:
      loadBalancer:
        servers:
          - url: "http://catalog:8002"
    # ... pos (8003), quoting (8004), docs-reader (8005), barcode (8006)
```

### Docker Compose producción — `docker-compose.prod.yml`

Crea este archivo junto al actual `docker-compose.yml`. Usa Traefik como gateway y **no expone puertos al host**:

```yaml
services:
  traefik:
    image: traefik:v3.3
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - ./traefik.yml:/etc/traefik/traefik.yml
      - ./dynamic.yml:/etc/traefik/dynamic.yml
      - acme:/acme

  auth:
    build: services/auth
    expose:
      - "8001"
    env_file: .env.production
    networks:
      - internal

  catalog:
    build: services/catalog
    expose:
      - "8002"
    env_file: .env.production
    networks:
      - internal

  pos:
    build: services/pos
    expose:
      - "8003"
    env_file: .env.production
    networks:
      - internal

  quoting:
    build: services/quoting
    expose:
      - "8004"
    env_file: .env.production
    networks:
      - internal

  docs-reader:
    build: services/docs-reader
    expose:
      - "8005"
    env_file: .env.production
    networks:
      - internal

  docs-barcode:
    build: services/docs-barcode
    expose:
      - "8006"
    env_file: .env.production
    networks:
      - internal

  db:
    image: postgres:16-alpine
    expose:
      - "5432"
    env_file: .env.production
    volumes:
      - pgdata:/var/lib/postgresql/data
    networks:
      - internal

  redis:
    image: redis:7-alpine
    expose:
      - "6379"
    command: ["redis-server", "--requirepass", "${REDIS_PASSWORD}"]
    networks:
      - internal

  minio:
    image: minio/minio
    expose:
      - "9000"
      - "9001"
    env_file: .env.production
    volumes:
      - minio_data:/data
    command: server /data --console-address ":9001"
    networks:
      - internal

volumes:
  pgdata:
  minio_data:
  acme:

networks:
  internal:
    driver: bridge
```

### `.env.production` — Variables de entorno producción

```
APP_ENV=production
APP_DEBUG=false

JWT_SECRET_KEY=<genera con: openssl rand -hex 32>
JWT_ALGORITHM=HS256
JWT_EXPIRY_MINUTES=30

DB_HOST=db
DB_PORT=5432
DB_USER=ferreclick
DB_PASSWORD=<generar>
DB_NAME=ferreclick

REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=<generar>

MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=ferreclick
MINIO_SECRET_KEY=<generar>
MINIO_BUCKET=ferreclick-docs

CORS_ORIGINS=["https://api.ferreclick.com"]

USE_SQLITE=false
```

### Tailscale — Acceso privado (alternativa a VPN)

Si no se quiere exponer nada público:

```
[Frontend desktop] ← Tailscale → [VPS: servicio interno]
```

- Cero puertos abiertos (solo salida a internet)
- Autenticación por dispositivo (solo tus PCs autorizados)
- Encriptación extremo a extremo
- Gratis para equipos pequeños

---

## 2. Frontend — Empaquetado .exe

### Herramienta: PyInstaller

Empaqueta `ui/main.py` + dependencias en un ejecutable de Windows.

### Comando base

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "FerreClick" ^
  --icon image.ico --version-file version_info.txt ui/main.py
# Output: dist/FerreClick.exe (~30-50 MB)
```

### Flags importantes

| Flag | Efecto |
|------|--------|
| `--onefile` | Un solo .exe (sin carpeta de DLLs) |
| `--windowed` | Sin ventana de consola |
| `--key <clave>` | Cifra bytecode con AES (ofuscación básica) |
| `--icon image.ico` | Icono personalizado |
| `--version-file version_info.txt` | Metadatos del ejecutable (CompanyName, Copyright, etc.) |

### Metadatos del ejecutable

El archivo `version_info.txt` en la raíz del proyecto incluye:

| Campo | Valor |
|-------|-------|
| CompanyName | Arturo Apaza |
| FileDescription | Ferre Click Arequipa - Sistema de Gestión |
| LegalCopyright | © 2026 Arturo Apaza. Todos los derechos reservados. |
| ProductName | Ferre Click Arequipa |

Se puede ver en Windows con clic derecho → Propiedades → Detalles.

### Mejoras progresivas de seguridad

| Nivel | Técnica | Qué hace | Costo |
|:-----:|---------|----------|:-----:|
| 1 | PyInstaller `--key` | Bytecode cifrado con AES | Gratis |
| 2 | **Firma digital** | Certificado de código (Sectigo, DigiCert) | ~€200-400/año |
| 3 | PyArmor | Ofuscación profesional (transforma bytecode, anti-debug) | ~€70/año |
| 4 | VMProtect / Themida | Máquina virtual ofuscada (muy difícil de reversear) | ~$150-300 |
| 5 | **Clave de licencia** | .exe verifica clave contra backend al arrancar | Desarrollo propio |

**Nota:** Nivel 1 + 2 + 5 es suficiente para el 99% de los casos. Nivel 3-4 solo si el software es objetivo de crackers dedicados.

### Actualizaciones

El .exe no se autoupdatea. Opciones:

- **Simple:** Publicar nueva versión en un link, el usuario descarga manual
- **Medio:** El .exe verifica versión contra backend al arrancar y redirige a descarga
- **Avanzado:** Implementar actualizador delta (ej: WinSparkle)

---

## 3. Pipeline CI/CD (GitHub Actions)

```
git push → Ruff (lint) → Mypy (types) → Pytest (tests)
         → Bandit (SAST) → pip-audit (vulns)
         → Build Docker images → Push a registry
         → Deploy to VPS via SSH + docker compose pull
```

---

## 4. Seguridad post-deploy (lista de verificación)

- [ ] JWT_SECRET_KEY de ≥32 chars generada con `openssl rand -hex 32`
- [ ] DB_PASSWORD, MINIO_PASSWORD, REDIS_PASSWORD cambiadas
- [ ] `APP_ENV=production` y `APP_DEBUG=false`
- [ ] CORS restringido a orígenes específicos
- [ ] Redis con `--requirepass`
- [ ] Solo puerto 443 abierto (Traefik)
- [ ] Firewall del VPS: solo 22 (SSH) + 443
- [ ] SSH con clave pública (sin password)
- [ ] Backups automáticos de PostgreSQL — `pg_dump` diario vía cron, retención 7 días, destino MinIO/S3
  ```bash
  # Ejemplo crontab (diario 3am):
  0 3 * * * pg_dump -U ferreclick ferreclick | gzip > /backups/ferreclick-$(date +\%F).sql.gz
  find /backups -name '*.sql.gz' -mtime +7 -delete
  ```
- [ ] Backup MinIO — replicar bucket a S3 (CLI `mc mirror`) o snapshot de volumen
- [ ] .exe firmado digitalmente
- [ ] Machine fingerprint implementado (sesiones atadas a hardware)
