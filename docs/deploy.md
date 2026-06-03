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

Traefik reemplaza la necesidad de exponer 6 puertos. Enruta por path:

```
https://api.ferreclick.com/auth     → auth-service:8000/auth
https://api.ferreclick.com/v1/products → catalog-service:8000/api/v1/products
```

Ventajas:
- Un solo puerto (443) expuesto al mundo
- Certificados TLS renovados automáticamente
- Rate limiting, IP whitelist, basic auth por endpoint
- Health checks automáticos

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
pyinstaller --onefile --windowed --name "FerreClick" ui/main.py
# Output: dist/FerreClick.exe (~30-50 MB)
```

### Flags importantes

| Flag | Efecto |
|------|--------|
| `--onefile` | Un solo .exe (sin carpeta de DLLs) |
| `--windowed` | Sin ventana de consola |
| `--key <clave>` | Cifra bytecode con AES (ofuscación básica) |
| `--icon icon.ico` | Icono personalizado |
| `--version-file version.txt` | Metadatos del ejecutable |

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
- [ ] Backups automáticos de PostgreSQL
- [ ] .exe firmado digitalmente
- [ ] Machine fingerprint implementado (sesiones atadas a hardware)
