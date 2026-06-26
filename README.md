# Ferre Click Arequipa — Rebuild y Arquitectura

Este repositorio contiene la documentación detallada, la narrativa de desarrollo, la arquitectura y los recursos para la transformación tecnológica de **Ferre Click Arequipa**. El proyecto consiste en el rediseño completo de un sistema heredado (legacy) compuesto por aplicaciones de escritorio desconectadas, migrándolo hacia una arquitectura moderna, segura e integrada de microservicios backend con clientes de escritorio optimizados.

---

## 📂 Índice de Documentación

A continuación se detallan los archivos del repositorio que registran los aspectos clave del sistema y el proceso de desarrollo. Haz clic en los enlaces para abrir cada documento directamente:

| Archivo | Propósito y Contenido |
| :--- | :--- |
| 📋 **[PRESENTACION-EJECUTIVA.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/PRESENTACION-EJECUTIVA.md)** | Resumen ejecutivo completo que compila el problema inicial, stack tecnológico, agentes de desarrollo, skills y roadmap del rebuild. |
| 📖 **[historia-desarrollo.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/historia-desarrollo.md)** | Narrativa cronológica del proyecto, registrando las decisiones técnicas críticas tomadas en cada fase del desarrollo. |
| 📈 **[avance.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/avance.md)** | Registro detallado y secuencial de avances de programación, archivos creados/modificados, pruebas y cobertura. |
| 🏗️ **[05-arquitectura-objetivo.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/05-arquitectura-objetivo.md)** | Especificación detallada del diseño técnico de microservicios, flujo de operaciones y el mecanismo de seguridad por Fingerprint de Hardware. |
| 🧭 **[06-roadmap-fases.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/06-roadmap-fases.md)** | Fases de planificación del rebuild, duraciones estimadas, dependencias y entregables principales. |
| 💡 **[idea.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/idea.md)** | Concepto original del sistema, detallando el flujo de login propuesto y el funcionamiento esperado de cada módulo de negocio. |
| 🖥️ **[02-guis-actuales.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/02-guis-actuales.md)** | Registro de la interfaz gráfica de usuario (GUI) del sistema actual y pautas visuales unificadas. |
| 🤖 **[03-agentes-desarrollo.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/03-agentes-desarrollo.md)** | Definición de los 11 agentes de desarrollo autónomos especializados y sus responsabilidades en la construcción. |
| 🛠️ **[04-skills-reutilizables.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/04-skills-reutilizables.md)** | Catálogo de habilidades y patrones de código compartidos que utilizan los agentes durante el desarrollo. |
| 📝 **[generar_presentacion.py](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/generar_presentacion.py)** | Script en Python que recopila la información del proyecto y genera la presentación formal de Word: [PRESENTACION-EJECUTIVA.docx](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/PRESENTACION-EJECUTIVA.docx). |

---

## ⚡ El Sistema Legacy vs. Arquitectura Objetivo

### Estado Legacy (Aislado)
El software original operaba mediante **5 aplicaciones de escritorio independientes** programadas en Python con CustomTkinter, sin base de datos compartida y con datos guardados localmente (archivos JSON o planillas Excel).
* **Caja Tienda (POS):** Movimientos registrados en un JSON local, sin concurrencia ni auditoría.
* **Cotizadores:** Búsquedas fuzzy directas en Excel o usando la base de datos externa Pinecone, con llamadas directas y redundantes a OpenAI GPT.
* **Documentación (PDF/Barcode):** Extracción local de PDFs con reglas comerciales fijas en el código (*hardcodeadas*).

### Arquitectura Objetivo (Microservicios + Thin Desktop Client)
La nueva solución distribuye la lógica del negocio en **microservicios contenerizados asíncronos** (FastAPI) conectados a una base de datos centralizada, manteniendo una interfaz ligera de escritorio en CustomTkinter:

```
┌──────────────────────────────────────────────────────────────────┐
│                        CLIENTES DESKTOP                          │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐  │
│  │  POS App   │  │  Cotizador │  │  Lector    │  │  Gestor   │  │
│  │CustomTkinter│  │CustomTkinter│  │  PDFs App  │  │  Catálogo │  │
│  │            │  │            │  │CustomTkinter│  │CustomTkinter│  │
│  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  │
│        └───────────────┴───────────────┴───────────────┘          │
│                           │ HTTPS (JWT Auth)                      │
├───────────────────────────┴──────────────────────────────────────┤
│                      API GATEWAY (Traefik)                        │
├─────┬────────┬────────┬────────┬────────┬────────┬──────────────┤
│Auth │  POS   │ Quoting│Catalog │  Docs  │Reports │ Notification │
│Svc  │  Svc   │  Svc   │  Svc   │  Svc   │  Svc   │     Svc      │
├─────┴────────┴────────┴────────┴────────┴────────┴──────────────┤
│                    Message Broker / Colas (Redis RQ)             │
├──────────────────────────────────────────────────────────────────┤
│         PostgreSQL 16 (pgvector) + Redis (cache/sesiones)         │
├──────────────────────────────────────────────────────────────────┤
│                     MinIO Object Storage (S3)                    │
└──────────────────────────────────────────────────────────────────┘
```

#### Ecosistema de Microservicios:
* **Auth Service** (Puerto `8001`): Registro, Login, JWT tokens, RBAC y limitación de tasa (*rate limiting*).
* **Catalog Service** (Puerto `8002`): CRUD unificado de productos con soporte para búsquedas vectoriales integradas mediante `pgvector`.
* **POS Service** (Puerto `8003`): Gestión de movimientos transaccionales de caja (ingresos/egresos) con soporte multipago.
* **Quoting Service** (Puerto `8004`): Cotizador inteligente en base a lenguaje natural con caché optimizada para llamadas a LLM de OpenAI.
* **Docs Reader** (Puerto `8005`): Extracción asíncrona de PDFs e identificación inteligente de numeraciones faltantes.
* **Docs Barcode** (Puerto `8006`): Mapeo de facturas de proveedores contra el catálogo para generar Excel formateados con códigos de barra de tipo **Ccode39**.

---

## 👥 Equipo de Desarrollo y Skills

El desarrollo y mantenimiento de esta base de código está diseñado para ser soportado por **11 agentes autónomos especializados** que colaboran asumiendo roles definidos y apoyándose en **11 skills reutilizables** estándar:

* **Roles de Agentes:** CustomTkinter GUI, Backend (FastAPI), Base de Datos, DevOps, Testing, Seguridad, LLM/IA, PDF/Documentos, Migración Legacy, Planificador y Documentador Técnico.
* **Skills Clave:** `customtkinter-gui` (interfaces de escritorio asíncronas), `python-fastapi` (scaffolding REST API), `python-sqlalchemy` & `python-alembic` (modelado y migraciones de DB), `auth-jwt-oauth2` (criptografía y tokens), `llm-openai-client` (manejo eficiente de tokens e IA) y `pdf-extraction` (procesamiento estructurado de archivos).

Para ver el desglose completo, consulta:
* [03-agentes-desarrollo.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/03-agentes-desarrollo.md)
* [04-skills-reutilizables.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/04-skills-reutilizables.md)

---

## 🚀 Resumen del Roadmap y Avances

El proyecto se planificó en fases progresivas. Actualmente se ha consolidado el desarrollo de los pilares de infraestructura y los servicios clave del negocio:

* **Fase 0 (Fundación):** Setup del monorepo, contenedores Docker, CI/CD, Auth Service y cliente CustomTkinter base con patrón *Frame-switching* para evitar fugas de memoria. [Completado]
* **Fase 1 (Catálogo):** Base de datos relacional PostgreSQL con seed de más de 2,400 productos e integración de la GUI de gestión. [Completado]
* **Fase 2 (POS / Caja Tienda):** Migración transaccional de caja, soporte de 3 métodos de pago fijos y generación de reportes físicos optimizados. [Completado]
* **Fase 3 (Cotizador Unificado):** Pipeline asíncrono con GPT-4o-mini, caché FIFO y lógica anti-doble llamada para notas de entrega. [Completado]
* **Fase 4 (Documentos / PDFs):** Implementación de los servicios independientes `docs-reader` y `docs-barcode`. [Completado]
* **Fase 8 (Seguridad, Auth y Polishing):** Rate limiting con slowapi en el backend, layouts responsivos y empaquetado del cliente desktop con icono dinámico. [Completado]

*Puedes revisar el histórico y los detalles de implementación en el archivo [avance.md](file:///c:/Users/Usuario/Documents/Trabajos/codigo/antigravity/mds-presentacion/avance.md).*

---

## ⚙️ Funcionalidades y Módulos del Sistema

El nuevo sistema reconstruido de **Ferre Click Arequipa** implementa las siguientes capacidades y reglas de negocio, diseñadas para resolver las debilidades de la infraestructura legacy:

### 1. Autenticación, Roles y Seguridad Física
* **Gestión de Accesos por Roles (RBAC):** La interfaz gráfica adapta su dashboard en función del rol de usuario (Gerente, Vendedor, Cajero, Administrador), bloqueando o mostrando dinámicamente pestañas y acciones.
* **Seguridad de Sesiones:** Inicio de sesión seguro con contraseñas encriptadas mediante `bcrypt` y validación de tokens JWT asimétricos con refresh token de larga duración.
* **Protección contra Fuerza Bruta:** El servicio de autenticación implementa *rate limiting* por dirección IP (`slowapi`) para mitigar peticiones excesivas en logins.
* **Fingerprint de Hardware (Bloqueo Físico):** Registro y validación automática de máquina mediante hash multicomponente (MAC de red + serial de disco duro + serial de placa base). Requiere coincidencia de al menos 2 de los 3 parámetros (regla 2 de 3) y limita a un máximo de 3 dispositivos autorizados en producción.

### 2. Caja Tienda (Punto de Venta / POS)
* **Persistencia Transaccional:** Registro de ingresos y egresos de caja directamente en PostgreSQL con integridad referencial completa (reemplazando los archivos JSON locales).
* **Control de Métodos de Pago:** Registro flexible de transacciones que admite múltiples métodos de pago por movimiento. En la visualización y reportes se estructuran tres columnas de control:
  * *Ingresos:* Pago 1 (Efectivo obligatorio), Pago 2 (Primer canal digital / Yape), Pago 3 (Segundo canal digital / BCP o Yape alternativo).
  * *Egresos:* Mapeo secuencial dinámico.
* **Reordenación por Arrastre:** Capacidad de reorganizar interactivamente el orden de los movimientos en pantalla basado en el orden secuencial (`sort_order`).
* **Reportes de Caja en PDF:** Exportación de resúmenes de caja optimizados para impresión de bajo consumo, con desglose de métodos de pago y una tabla de conciliación para calcular la entrega física neta restando los cobros digitales.

### 3. Catálogo de Productos y Búsqueda Vectorial
* **Inventario Unificado:** Consolidación de más de 2,400 productos unificando las bases de datos de `lista.xlsx` y `productos.xlsx` en una tabla relacional estructurada.
* **Búsqueda Semántica con pgvector:** Búsquedas ultra rápidas de productos por similitud de significado textual e indexación vectorial en PostgreSQL, reduciendo la dependencia de servicios externos.
* **Paginación y Modales de Edición:** UI de catálogo responsiva con carga paginada y modales asíncronos para crear/editar registros sin congelar la ventana del cliente.

### 4. Cotizador Inteligente (Notas de Entrega / Quoting)
* **Procesamiento de Lenguaje Natural:** Pipeline que envía textos de pedidos (como mensajes informales de WhatsApp) a GPT-4o-mini para su normalización en un listado estructurado de ítems.
* **Caché y Robustez de IA:** Cliente con reintentos exponenciales asíncronos y caché FIFO de 128 registros para reducir el consumo y costo del API de OpenAI.
* **Fuzzy Matching y Conversión de Medidas:** Mapeo de coincidencias difusas (`rapidfuzz`) con el inventario real y conversión automática de empaques especiales (Bolsón, Bolsita, Paquete, Caja, Cajón) a sus equivalentes unitarios definidos en base de datos.
* **Persistencia y Limpieza (Wipe):** El flujo evita doble llamada de IA al guardar cotizaciones previsualizadas de la UI y ejecuta un vaciado (*wipe*) absoluto de la base de datos temporal de cotizaciones tras una exportación exitosa a Excel.

### 5. Lectura y Extracción de PDFs
* **Extracción de Texto con pdfplumber:** Extracción de datos comerciales de notas de pedido en formato PDF, ignorando marcas de agua o duplicados por copia al carbón. Mapea códigos de vendedor a nombres reales y detecta zonas (ej: Arequipa).
* **Detección de Vacíos (Gaps):** Algoritmo que analiza los prefijos de las series de facturación e identifica notas faltantes, renderizándolas visualmente en la UI como alertas de color rojo.
* **Higiene de Datos:** El servidor elimina físicamente los PDFs subidos y su caché en disco inmediatamente después de procesarlos o presionar el botón de limpieza.

### 6. Carga de Facturas y Códigos de Barra
* **Matching de Facturas de Proveedores:** Escaneo de ítems de facturas de proveedores y matching contra el catálogo local para asociar códigos internos. Los elementos no identificados (score < 80%) se marcan para revisión.
* **Generación de Códigos de Barra:** Exportación a Excel donde la columna del código se genera y delimita en formato de tipografía de escáner **Ccode39** (`*CODE*`).
* **Auto-limpieza del Módulo:** Eliminación instantánea del PDF e historial local tras exportar para evitar la colisión de nombres de archivo y duplicidad de registros en ejecuciones futuras.

