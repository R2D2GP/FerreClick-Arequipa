# AGENTS.md — Cómo Funciona el Sistema Actual

## Arquitectura General

El sistema es un conjunto de **5 aplicaciones desktop independientes**, todas en Python 3.11 con interfaz CustomTkinter. No hay backend central ni base de datos compartida. Un **Lanzador Central** las orquesta lanzándolas como procesos hijos con autenticación mediante token de tiempo limitado.

Cada aplicación es autocontenida: tiene su propia UI, su propia lógica y su propio almacenamiento (JSON o Excel). No se comunican entre sí. Esto debe replanearse por completo para migrar a una arquitectura backend segura, escalable y multiusuario.

---

## 1. Lanzador Central

### Cómo funciona hoy

Es el menú principal. Se ejecuta de forma invisible sin ventana de terminal y abre una ventana con 5 tarjetas, una por cada sistema.

Cuando el usuario hace clic en una tarjeta, el lanzador genera un código de autenticación único usando el nombre del sistema y el momento exacto, lo inyecta como variable de entorno y ejecuta el subsistema como proceso hijo independiente.

Cada subsistema, al arrancar, lee esa variable, verifica que el código sea válido y que no haya expirado (máx 2 minutos). Si falla, se cierra mostrando un error. Esto evita que los módulos se ejecuten directamente sin pasar por el lanzador, aunque es un mecanismo débil que debe reemplazarse con autenticación real basada en JWT y roles de usuario.

### Cómo funcionará en el rebuild

El "Lanzador Central" se convierte en un **Auth Service** con API REST y un **API Gateway** como punto único de entrada. Todo el sistema requiere autenticación obligatoria:

```
1. Usuario abre la Web UI (o Desktop UI)
       ↓
2. Ve pantalla de LOGIN:
   - Campo: usuario
   - Campo: contraseña
   - Botón: Ingresar
       ↓
3. El frontend envía credenciales al Auth Service
   POST /api/v1/auth/login
   { "username": "...", "password": "..." }
       ↓
4. Auth Service valida contra PostgreSQL:
   - ¿Existe el usuario?
   - ¿La contraseña es correcta? (bcrypt)
   - ¿La cuenta está activa?
       ↓
5. Si es válido → devuelve JWT:
   {
     "access_token": "...",
     "refresh_token": "...",
     "user": {
       "id": 1,
       "username": "cajero1",
       "role": "cajero",
       "name": "Juan Pérez"
     }
   }
       ↓
6. El frontend guarda el JWT (httpOnly cookie o localStorage)
       ↓
7. Muestra el DASHBOARD con los módulos que el ROL del usuario permite:
   - admin      → ve los 5 módulos
   - cajero     → solo ve Caja Tienda
   - vendedor   → solo ve Cotizador (Contador Bolsones)
   - gerente    → ve Reportes y Lector PDFs
       ↓
8. Al hacer clic en un módulo, el frontend llama a la API del servicio
   correspondiente, enviando el JWT en el header:
   Authorization: Bearer <access_token>
       ↓
9. Cada servicio valida el JWT antes de procesar cualquier request:
   - Token expirado → 401 Unauthorized
   - Rol sin permiso → 403 Forbidden
   - Token válido → procesa y responde
```

**Reglas:**
- Sin login válido → no se ve nada
- Sin JWT → las APIs rechazan con 401
- Sin el rol adecuado → devuelven 403
- El JWT expira (ej: 30 min) y se renueva con refresh token
- Los passwords se almacenan con bcrypt, nunca en texto plano
- El acceso directo sin pasar por el gateway no existe: todo pasa por APIs protegidas

---

## 2. Caja Tienda (Punto de Venta)

**Objetivo:** Registrar ingresos y egresos de la ferretería.

El usuario ve una ventana con dos secciones: Movimientos (inicio) y Reportes.

En Movimientos hay botones para crear Ingresos o Egresos. Al hacer clic se abre un modal donde completa fecha, concepto, método de pago (hasta 3 líneas, tipo combo + monto) y montos. Para ingresos la primera línea es siempre Efectivo. Para egresos elige entre opciones como Flete, Factura, Almuerzo, Viáticos, Devolución, Préstamo, etc. El total se calcula automáticamente sumando montos.

Al guardar, el movimiento se persiste en un archivo JSON. La pantalla muestra una tabla agrupada por fecha con filas alternando colores. Los egresos se ven en rojo. El usuario puede reordenar movimientos, modificarlos o eliminarlos.

En Reportes selecciona un rango de fechas, genera vista previa y exporta a PDF. El PDF incluye tabla de movimientos, desglose por método de pago, egresos por tipo, y cálculo de saldo final.

**Para el rebuild:** Este módulo necesita migrar de JSON a base de datos relacional con transacciones, autenticación de usuario, multisesión y auditoría de movimientos.

---

## 3. Contador Bolsones (Cotizador IPS)

**Objetivo:** Tomar pedidos de plomería escritos en lenguaje natural (como mensajes de WhatsApp) y convertirlos en cotizaciones formales.

El usuario abre una ventana con estilo chat. Escribe su pedido (ej: "Codo 1/2 8 bolsones, tubo 3/4 4 paquetes") y presiona Enter. El sistema:

a) Envía el texto a GPT-4o-mini junto a un prompt extenso con reglas detalladas de normalización: cómo interpretar cada producto de plomería, qué formato usar, cómo manejar fracciones (½, ¾), cómo inferir productos con errores ortográficos, qué unidad asignar por defecto (bolsón, bolsita, paquete, caja).

b) GPT devuelve una lista estructurada con cada producto normalizado, cantidad y unidad.

c) Cada producto se busca en un catálogo Excel (`lista.xlsx`) usando fuzzy matching con score mínimo de 80%.

d) Si encuentra el producto, convierte unidades: si el cliente pidió "bolsones" multiplica por lo que lleva cada bolsón, si pidió "bolsitas" multiplica por lo que lleva cada bolsita, si pidió "total" suma ambas y muestra desglose.

e) Muestra resultados en el chat y permite exportar a Excel usando una plantilla predefinida (`Nota-de-entrega-DIFERCOP.xlsx`).

**Para el rebuild:** La lógica de normalización con GPT debe pasar a un servicio backend con cola de procesamiento, caché de respuestas, control de costos de API y rate limiting por usuario. El catálogo Excel debe migrar a base de datos con versioneo y búsqueda vectorial.

---

## 4. Nota a Excel (Cotizador IA con Búsqueda Vectorial)

**Objetivo:** Similar al anterior pero usando búsqueda semántica vectorial en lugar de fuzzy matching.

El usuario pega un pedido en texto libre y hace clic en generar. El sistema:

a) Envía el texto a GPT-4o-mini que devuelve JSON estructurado con cliente, fecha, vendedor, condición de pago y lista de productos.

b) Para cada producto, genera un embedding vectorial y lo busca en una base de datos vectorial (Pinecone, índices "productos" y "clientes"). Si la similitud supera cierto umbral, obtiene nombre exacto y precio.

c) Si hay cliente, lo busca del mismo modo para obtener nombre, dirección, teléfono y RUC.

d) Abre una plantilla Excel (`notas.xlsx`), llena celdas con datos del cliente, vendedor, fecha, condición de pago y productos, y guarda el archivo con timestamp.

**Para el rebuild:** Este módulo duplica funcionalidad con el anterior. Ambos cotizadores deben unificarse en un solo servicio backend con pipelines de normalización configurables. Pinecone debe reemplazarse o complementarse con pgvector para evitar dependencia externa y simplificar la arquitectura.

---

## 5. Lector PDFs

**Objetivo:** Extraer datos de notas de pedido en PDF y consolidarlas en Excel.

El usuario carga archivos PDF, los lista en pantalla con opción de eliminar individualmente o limpiar todo, y hace clic en procesar. Por cada archivo:

a) Extrae el texto plano del PDF.

b) Mediante búsqueda de patrones identifica: código de vendedor (lo mapea a un nombre: Gerencia, Sidney, Carlos, Fabricio, Aracely, Margarita), nombre del cliente, total de la nota, fecha y dirección.

c) Si el vendedor es de Arequipa, marca la zona como "Arequipa".

d) Detecta notas duplicadas (mismo número de nota) y faltantes (huecos en la secuencia numérica).

e) Muestra un log coloreado en pantalla con cada resultado.

f) Exporta a Excel con las columnas: número de nota, vendedor, nombre del cliente, total, mes y zona.

**Para el rebuild:** La extracción de PDFs debe pasar a un servicio async con cola de procesamiento, soporte para OCR en PDFs escaneados, y almacenamiento de archivos en object storage (MinIO/S3). La lógica de detección de vendedores y zonas debe ser configurable desde base de datos, no hardcodeada.

---

## 6. Código de Barra

**Objetivo:** Procesar facturas PDF de proveedores para identificar productos y generar un Excel con códigos de barra para imprimir etiquetas.

El usuario selecciona uno o más PDFs y hace clic en procesar. Por cada archivo:

a) Valida que sea un PDF genuino.

b) Extrae texto de hasta 2 páginas.

c) Busca líneas que empiecen con un número (cantidad) seguidas de texto (producto) y un precio al final.

d) Limpia el nombre del producto (quita precios del texto, fusiona nombres duplicados por columnas) y lo normaliza.

e) Busca el producto en un catálogo Excel (`productos.xlsx`) usando fuzzy matching. Si la similitud es baja, marca el código como "REVISAR" para corrección manual.

f) Muestra resultados en tabla.

g) Exporta a Excel con la columna de códigos configurada con una fuente especial para scanners de código de barras.

**Para el rebuild:** Este módulo debe integrarse con el servicio de catálogo unificado. El matching difuso debe centralizarse y compartirse con el cotizador. La generación de códigos de barra debe ser un endpoint del backend que devuelva el Excel generado.

---

## Resumen para el Rebuild

| Sistema | Propósito | Almacena hoy | Debe migrar a |
|---------|-----------|-------------|---------------|
| Caja Tienda | POS: ingresos/egresos | JSON | PostgreSQL + API REST |
| Contador Bolsones | Cotizador IPS | Excel (`lista.xlsx`) + GPT directo | Servicio backend + cola + catálogo en DB |
| Nota a Excel | Cotizador IA vectorial | Pinecone + Excel (`notas.xlsx`) + GPT directo | Unificarse con Contador Bolsones |
| Lector PDFs | Extraer datos de PDFs | Excel | Servicio async + object storage |
| Código Barra | Facturas + códigos | Excel (`productos.xlsx`) | Servicio catálogo unificado |

**Reglas del rebuild:**
- Un backend general con API REST segura (JWT, HTTPS, rate limiting)
- Una base de datos compartida (PostgreSQL) con migraciones
- Un servicio de autenticación para multiusuario
- Colas de procesamiento para tareas pesadas (PDFs, LLM)
- Logs centralizados y observabilidad
- Los Excel y plantillas actuales se conservan como recursos del sistema
- Todo el código legacy se reescribe desde cero sin ataduras a nombres de archivo viejos
- **Todo el frontend será CustomTkinter** — sin React, sin web. Cada servicio backend expone APIs REST que los clientes desktop consumen. Las GUIs actuales se conservan visualmente pero se reescriben para apuntar al backend
