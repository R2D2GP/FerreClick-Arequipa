# GUIs del Sistema Actual — Referencia Visual

> Propósito: Documentar el diseño visual exacto de cada interfaz para conservarlo en el nuevo sistema.
> Todas las GUIs siguen UNA MISMA LÍNEA GRÁFICA: modo oscuro, tema azul, esquinas redondeadas, diseño plano.

---

## Sistema de Diseño Unificado

Todas las interfaces del sistema comparten estos elementos visuales:

```
╔══════════════════════════════════════════════════════════════╗
║                SISTEMA DE DISEÑO — FERRE CLICK              ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  Modo:        OSCURO                                        ║
║  Tema base:   AZUL (#1E4D7A / #2A6BAA)                      ║
║  Fondo ppm:   #1A1D23                                       ║
║  Fondo card:  #2b2b2b                                       ║
║  Texto ppm:   #ffffff                                        ║
║  Texto sec:   #8899AA                                       ║
║                                                              ║
║  Esquinas:    10px (botones), 14px (tarjetas)               ║
║  Bordes:      2px sólido color acento                        ║
║  Sombras:     No (diseño plano)                              ║
║  Fuente:      CustomTkinter default (Segoe UI)              ║
║                                                              ║
║  ACENTOS POR MÓDULO:                                        ║
║    Lanzador     → cada módulo tiene su color acento         ║
║    Caja Tienda  → Azul    (#1E4D7A)                         ║
║    Cotizador    → Verde   (#1A6B4A)                         ║
║    Nota a Excel → Morado  (#6B2F7A)                         ║
║    Lector PDFs  → Ámbar   (#6B5A1A)                         ║
║    Código Barra → Marrón  (#A0522D)                         ║
║                                                              ║
║  BOTONES:                                                    ║
║    Confirmar → Verde  (#2ECC71 → #27AE60)                   ║
║    Cancelar  → Rojo   (#E74C3C → #C0392B)                  ║
║    Acción    → Azul   (#1E4D7A → #2A6BAA)                  ║
║    Neutro    → Gris   (#4D4D4D → #666666)                  ║
║    Peligro   → Rojo   (#B03A2E → #7B241C)                  ║
║                                                              ║
║  TABLAS:                                                     ║
║    Fondo header:  #333333                                    ║
║    Fondo filas:   #1e1e1e / #252525 (alternan)              ║
║    Texto:         #ffffff                                    ║
║    Egresos:       #ff6666                                    ║
║    Selección:     #2e7d32 (verde)                           ║
║                                                              ║
║  MODALES:                                                    ║
║    Fondo:         #1A1D23                                    ║
║    Input:         borde #444444                              ║
║    Titulo:        bold 17px                                  ║
║                                                              ║
║  BARRA DE PROGRESO:                                          ║
║    Color:         azul acento del módulo                     ║
║                                                              ║
║  ESTADOS COMUNES:                                            ║
║    Loading:       "⏳ Procesando..." + botón disabled        ║
║    Éxito:         "✓ Mensaje" en verde                       ║
║    Error:         "✗ Mensaje" en rojo                       ║
║    Empty:         texto gris instructivo                    ║
║    Disabled:      botón grisáceo, sin hover                 ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
```

---

## 1. Lanzador Central

```
┌───────────────────────────────────────────────────────────────┐
│                                                               │
│               🛠️  SISTEMA DE GESTIÓN                          │
│               FERRETERÍA                                      │
│                                                               │
│  ┌───────────────────────────────────────────────────────┐    │
│  │ 📟  CAJA TIENDA                               [ ▶ ]  │    │
│  │     Punto de venta - Ingresos y Egresos               │    │
│  │ ▌ azul                                                 │    │
│  └───────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌───────────────────────────────────────────────────────┐    │
│  │ 📦  CONTADOR BOLSONES                         [ ▶ ]  │    │
│  │     Cotizador de productos IPS                        │    │
│  │ ▌ verde                                                │    │
│  └───────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌───────────────────────────────────────────────────────┐    │
│  │ 📄  NOTA A EXCEL                              [ ▶ ]  │    │
│  │     Cotizador automático IA                           │    │
│  │ ▌ morado                                               │    │
│  └───────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌───────────────────────────────────────────────────────┐    │
│  │ 📄  LECTOR PDFS                               [ ▶ ]  │    │
│  │     Procesa notas PDF a Excel                         │    │
│  │ ▌ ámbar                                                │    │
│  └───────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌───────────────────────────────────────────────────────┐    │
│  │ 🏷️  CODIGO DE BARRA                          [ ▶ ]  │    │
│  │     Procesa facturas PDF a Excel con códigos de barra│    │
│  │ ▌ marrón                                               │    │
│  └───────────────────────────────────────────────────────┘    │
│                                                               │
│                    ┌──────────────┐                           │
│                    │    SALIR     │                           │
│                    └──────────────┘                           │
│                                                               │
│   ✓ Caja Tienda iniciado correctamente                       │
│                                                               │
└───────────────────────────────────────────────────────────────┘
        620 x 700px  |  No redimensionable  |  Ventana principal
```

**Elementos del diseño:**
- Título grande centrado con icono 🛠️
- Subtítulo gris secundario
- 5 tarjetas apiladas, cada una con borde izquierdo de color (acento del módulo)
- Icono grande a la izquierda, nombre en blanco negrita, descripción en gris
- Botón ▶ redondo con el color del módulo (hover más claro)
- Toda la tarjeta es clickeable, no solo el botón
- Botón SALIR rojo peligro abajo centrado
- Label de estado verde (éxito) o rojo (error) debajo

**Estados:**
| Elemento | Normal | Hover |
|----------|--------|-------|
| Card azul | Borde `#1E4D7A` | Botón `#2A6BAA` |
| Card verde | Borde `#1A6B4A` | Botón `#2A8A5C` |
| Card morado | Borde `#6B2F7A` | Botón `#8A3FA0` |
| Card ámbar | Borde `#6B5A1A` | Botón `#8A752A` |
| Card marrón | Borde `#A0522D` | Botón `#CD853F` |
| Botón SALIR | `#B03A2E` | `#7B241C` |
| Label éxito | `#4CAF50` | — |
| Label error | `#E74C3C` | — |

---

## 2. Caja Tienda — Pantalla Principal (Movimientos)

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  ▌ Caja Eximp Frereg                                                      [  Reportes  ]     │
│                                                                                              │
│  Registro de movimientos                                    [Nuevo Ingreso] [Nuevo Egreso]  │
│                                                                                              │
│  ┌── 25-05-2026 ──────────────────────────────────────────────────────────────── [X] ──┐   │
│  │                                                                                      │   │
│  │ Orden  │ Concepto          │ Método Pago 1     │ Método Pago 2    │ ...  │ Monto   │   │
│  │────────┼───────────────────┼───────────────────┼──────────────────┼──────┼─────────┤   │
│  │ [▲][▼] │ Venta del día     │ 150.00 (Efectivo) │ 50.00 (Yape)    │ ...  │ 200.00  │   │
│  │ [▲][▼] │ Pago cliente      │ 80.00 (Efectivo)  │ -                │ ...  │  80.00  │   │
│  │ [▲][▼] │ Pago flete        │ -25.00 (Flete 1)  │ -                │ ...  │ -25.00  │ ← rojo
│  │        │                   │                   │                  │      │         │   │
│  └────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                              │
│  ┌── 24-05-2026 ──────────────────────────────────────────────────────────────── [X] ──┐   │
│  │                                                                                      │   │
│  │ Orden  │ Concepto          │ Método Pago 1     │ Método Pago 2    │ ...  │ Monto   │   │
│  │────────┼───────────────────┼───────────────────┼──────────────────┼──────┼─────────┤   │
│  │ [▲][▼] │ Venta materiales  │ 320.00 (Efectivo) │ 180.00 (BCP)    │ ...  │ 500.00  │   │
│  │ [▲][▼] │ Pago proveedor    │ -450.00 (Factura) │ -                │ ...  │ -450.00 │ ← rojo
│  └────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                              │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
        1400 x 800px  |  Scroll vertical en tabla de fechas
```

**Elementos del diseño:**
- Header con nombre del sistema y barra acento azul a la izquierda
- Botón "Reportes" a la derecha (acción secundaria)
- Título de sección grande negrita
- Botones de acción: "Nuevo Ingreso" verde confirmar, "Nuevo Egreso" rojo cancelar
- Tablas agrupadas por fecha, cada una con:
  - Header de fecha con botón ✕ rojo para eliminar el día completo
  - Encabezados de columna en griso oscuro
  - Filas alternando grises (#1e1e1e / #252525)
  - Botones ▲▼ grises para reordenar (▲ deshabilitado en primero, ▼ en último)
  - Egresos en rojo (#ff6666)
  - Botón "Modificar" azul (#3b82f6) en cada fila

**Modal — Nuevo Ingreso / Nuevo Egreso:**

```
┌─────────────────────────────────────────────────────────────────────┐
│  Nuevo Ingreso                                                     │
│                                                                     │
│  Fecha:       [ 25-05-2026 ▾ ]    ← DatePicker calendario          │
│                                                                     │
│  Concepto:    [________________________________________]           │
│                          input texto libre                          │
│                                                                     │
│  Efectivo:    [________________]    ← Ingreso: fijo, Egreso: combo │
│                                                                     │
│  Tipo 2:      [Seleccionar opción ▾]  [________________]           │
│               combo desplegable          monto (disabled si vacío)  │
│                                                                     │
│  Tipo 3:      [Seleccionar opción ▾]  [________________]           │
│               (solo en Ingresos)                                    │
│                                                                     │
│  Monto Final: [          250.00         ]  ← readonly, auto-suma   │
│                                                                     │
│               [  Agregar  ]    [ Cancelar ]                         │
│                verde confirmar    rojo cancelar                     │
└─────────────────────────────────────────────────────────────────────┘
        850 x 580px  |  Modal centrado  |  Egresos: sin Tipo 3
```

**Modal — Editar Movimiento:**

```
┌─────────────────────────────────────────────────────────────────────────┐
│  Editar Movimiento                                                     │
│                                                                         │
│  Fecha:       [ 25-05-2026 ▾ ]   ← precargada                          │
│  Concepto:    [Venta del día________________________]  ← precargado    │
│                                                                         │
│  Tipo 1:      [Efectivo ▾]  [150.00]  ← precargado                     │
│  Tipo 2:      [Yape 'Eximp' ▾]  [50.00]                                │
│  Tipo 3:      [Seleccionar opción ▾]  []                                │
│                                                                         │
│  Monto Final: [          200.00         ]  ← readonly                  │
│                                                                         │
│       [ Guardar ]    [ Eliminar ]    [ Cancelar ]                       │
│        verde          rojo peligro    gris neutro                       │
└─────────────────────────────────────────────────────────────────────────┘
        900 x 560px  |  Eliminar pide confirmación antes de borrar
```

**Opciones de combos:**
```
Ingresos:  Efectivo | Yape 'Eximp' | BCP 'Eximp' | Yape 'Fredy'
           BCP 'Fredy' | Yape 'Reyna' | Yape 'Andrea'

Egresos:   Flete 1 | Flete 2 | Flete 3 | Factura 1 | Factura 2
           Factura 3 | Almuerzo | Viáticos | Devolución
           Préstamo | Recarga | Deuda pendiente | Servicio
```

---

## 3. Caja Tienda — Reportes

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  ▌ Caja Eximp Frereg                                                    [  Movimientos  ]     │
│                                                                                              │
│  Generar Reporte                                                                             │
│                                                                                              │
│  Fecha de inicio: [ 01-05-2026 ▾ ]    Fecha de fin: [ 25-05-2026 ▾ ]    [  Generar  ]        │
│                                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────────────────────┐    │
│  │ Fecha       │ Concepto       │ Método Pago 1  │ Método Pago 2 │ ... │ Monto Final  │    │
│  │─────────────┼────────────────┼────────────────┼───────────────┼─────┼──────────────│    │
│  │ 01-05-2026  │ Venta día      │ 500.00 (Efec)  │ 200.00 (Yape) │ ... │ 700.00       │    │
│  │ 02-05-2026  │ Pago flete     │ -30.00 (Fl 1)  │ -             │ ... │ -30.00       │    │
│  │ ...         │ ...            │ ...            │ ...           │ ... │ ...          │    │
│  └──────────────────────────────────────────────────────────────────────────────────────┘    │
│                                                                                              │
│                                  Total: 1250.00                                              │
│                                                                                              │
│                                                           [ Exportar a PDF ]                 │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Elementos del diseño:**
- Mismo header que Movimientos con botón de navegación inversa
- Título "Generar Reporte"
- Dos DatePicker: fecha inicio y fecha fin, con botón "Generar" azul acción
- Tabla de resultados con mismas columnas que movimientos
- Label "Total:" abajo en negrita
- Botón "Exportar a PDF" azul, deshabilitado hasta generar

**PDF generado (fpdf2):**
```
┌─────────────────────────────────────────────────┐
│  Planilla del 01-05-2026 al 25-05-2026          │
│                                                 │
│  Fecha     Concepto     Pago1    Pago2   Monto  │
│  ────────  ───────────  ───────  ──────  ─────  │
│  01-05-26  Venta día    500.00   200.00  700.00 │
│  02-05-26  Pago flete   -30.00   -        -30.00│
│                                                 │
│  Total Ingresos                        700.00   │
│  Yape 'Eximp'                          -200.00  │
│  Egreso: Flete 1                       -30.00   │
│  Total a entregar                      470.00   │
│                                                 │
│  ─────────────────────────────────────────────  │
│  Sistema desarrollado por la empresa Plot Point │
└─────────────────────────────────────────────────┘
```

---

## 4. Cotizador (Contador Bolsones)

```
┌─────────────────────────────────────────────────────────────────┐
│  ▌ Cotizador IPS                                                │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐     │
│  │ Hola 👋 Pega tu pedido de productos IPS               │     │
│  │ y te ayudaré a cotizarlo.                             │     │
│  │                                                        │     │
│  │ Ejemplo: "Codo 1/2...8 bolsones"                      │     │
│  └────────────────────────────────────────────────────────┘     │ ← burbuja gris
│                                                                  │
│                                    ┌────────────────────────┐   │
│                                    │ Codo 1/2 8 bolsones    │   │ ← burbuja usuario
│                                    │ tubo 3/4 4 paquetes    │   │
│                                    └────────────────────────┘   │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐     │
│  │ ✔ 2 producto(s) encontrado(s)                         │     │
│  │ ─────────────────────────────                         │     │
│  │ 📦 Codo IPS de ½' x 90°                              │     │ ← burbuja éxito
│  │    Pedido: 8 BOLSONES                                  │     │
│  │    ➡ Total: 400 unidades (BOLSÓN)                    │     │
│  │    💰 Precio: S/ 2.50                                 │     │
│  │                                                        │     │
│  │ ─────────────────────────────                         │     │
│  │ 📦 Tubo IPS de ¾'                                    │     │
│  │    Pedido: 4 PAQUETES                                  │     │
│  │    ➡ Total: 40 unidades (PAQUETE)                    │     │
│  │    💰 Precio: S/ 15.00                                │     │
│  └────────────────────────────────────────────────────────┘     │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ Escribe tu pedido aquí...                               │    │ ← input
│  └─────────────────────────────────────────────────────────┘    │
│                                                                  │
│  ┌──────────────────────┐  ┌──────────────────────┐            │
│  │       Enviar         │  │   Exportar Excel      │            │
│  │      azul acción     │  │  verde confirmar      │            │
│  └──────────────────────┘  └──────────────────────┘            │
└─────────────────────────────────────────────────────────────────┘
        700 x 650px  |  No redimensionable
```

**Elementos del diseño:**
- Barra acento verde (#1A6B4A) en el header con nombre del módulo
- Estilo chat con burbujas:
  - Bot: gris (#e5e7eb), texto oscuro, alineada izquierda
  - Usuario: azul acción (#2563eb), texto blanco, alineada derecha
  - Éxito: verde claro borde verde, con iconos 📦 💰
  - Error: rojo claro (#fee2e2), texto rojo (#dc2626)
  - Loading: gris con texto en cursiva "⏳ Procesando..."
- Input de texto de 80px alto
- Botón "Enviar" azul / "Exportar Excel" verde (deshabilitado hasta tener resultados)
- Scroll automático al último mensaje

**Estados:**

| Estado | Burbuja | Texto |
|--------|---------|-------|
| Inicio | "Hola 👋 ..." instructivo | Gris |
| Enviando | "⏳ Procesando..." | Cursiva gris |
| Éxito | Resultados en verde | ✔ productos, 💰 precios |
| Error | Mensaje de error | Rojo |
| Export | Botón verde habilitado | — |

---

## 5. Nota a Excel

```
┌───────────────────────────────────────────────────────────────┐
│                                                               │
│           📋 COTIZADOR AUTOMÁTICO                             │
│           FerreClick - Sistema de Cotizaciones                │
│                                                               │
│  Pega aquí el pedido del cliente:                             │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │                                                         │  │
│  │  Para Castillo 1 de mollendo                           │  │
│  │  14 tubo ips de media pulgada                          │  │
│  │  24 válvula de media plastisur                         │  │
│  │  6 spring Dino blanco brillo                           │  │  ← borde morado
│  │  seis estrellas andino negro brillo                    │  │    #6B2F7A
│  │  ...                                                    │  │
│  │                                                         │  │
│  └─────────────────────────────────────────────────────────┘  │
│              660 x 250px  |  Esquinas 10px                    │
│                                                               │
│  ┌──────────────────────────┐  ┌──────────────────────────┐   │
│  │    🗑️ LIMPIAR             │  │  ✅ GENERAR PROFORMA    │   │
│  │    rojo peligro           │  │  verde confirmar        │   │
│  └──────────────────────────┘  └──────────────────────────┘   │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  ✓ Finalizado: nota_cotizada_20260525_093158.xlsx       │  │
│  │  Fondo oscuro  |  texto verde éxito (#2CC985)           │  │
│  └─────────────────────────────────────────────────────────┘  │
│                                                               │
└───────────────────────────────────────────────────────────────┘
        700 x 600px  |  No redimensionable
```

**Elementos del diseño:**
- Título con icono 📋 y acento morado (#6B2F7A)
- Área de texto grande con borde morado de 2px y esquinas 10px
- Dos botones grandes (50px alto):
  - LIMPIAR: rojo peligro (#B03A2E)
  - GENERAR PROFORMA: verde confirmar (#1E8449 → hover #145A32)
- Frame de estado con fondo oscuro, texto verde éxito
- Sin tablas ni datos intermedios: solo input → proceso → resultado

**Estados del botón:**
```
Normal:  [  ✅ GENERAR PROFORMA  ]   verde
Loading: [  ⏳ PROCESANDO...     ]   deshabilitado
```

**Estados del label:**
```
Inicial:  "Listo para cotizar."                verde
Progreso: "Analizando el texto con IA..."       verde
Éxito:    "✓ Finalizado: [archivo]"             verde
Error:    "❌ Error: [mensaje]"                 rojo
```

---

## 6. Lector PDFs

```
┌─────────────────────────────────────────────────────────────────┐
│  ▌ Procesador de Notas PDF                                      │
│                                                                 │
│  ┌─ Archivos PDF ──────────────────────────────────────────┐   │
│  │                                                          │   │
│  │  📄 0001_nota.pdf                                 [✕]  │   │
│  │  📄 0002_nota.pdf                                 [✕]  │   │
│  │  📄 0003_nota.pdf                                 [✕]  │   │
│  │                                                          │   │
│  │  [+ Añadir archivos]    [Limpiar todo]                   │   │
│  │   azul acción             gris neutro                    │   │
│  └──────────────────────────────────────────────────────────┘   │
│      130px alto  |  scroll si hay muchos                       │
│                                                                 │
│  ╔══════════════════════════════════════════════════════════════╗│
│  ║                     PROCESAR PDFs                           ║│
│  ║  40px alto  |  negrita bold  |  ocupa todo el ancho        ║│
│  ╚══════════════════════════════════════════════════════════════╝│
│                                                                 │
│  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░  65%                    │
│  └──────────────────────────────┘                               │
│   barra de progreso ámbar     label                             │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  ✔ Nota 0001 — Sidney — S/ 1,250.00                    │   │ ← verde
│  │  ⚠ Nota duplicada: 0002 (0002_nota.pdf)                │   │ ← ámbar
│  │  ✔ Nota 0003 — Carlos — S/ 830.00                      │   │ ← verde
│  │  ✗ Error al procesar 0004_nota.pdf                     │   │ ← rojo
│  └─────────────────────────────────────────────────────────┘   │
│      200px alto  |  Textbox log  |  scroll vertical            │
│                                                                 │
│  Procesados: 3    Duplicados: 1    Faltantes: 1    Errores: 1  │
│                                                                 │
│  [Abrir reporte]    [Nuevo proceso]                             │
│   verde confirmar     gris neutro                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
        800 x 700px  |  Mínimo 700 x 600px
```

**Elementos del diseño:**
- Barra acento ámbar (#6B5A1A) en header
- Frame de archivos con lista dinámica, cada item con botón ✕ rojo
- Botón "Procesar PDFs" ancho completo, negrita
- Barra de progreso en color ámbar con label de porcentaje
- Log de texto con 3 colores de estado:
  - ✔ Verde éxito
  - ⚠ Ámbar advertencia
  - ✗ Rojo error
- Labels de resumen (Procesados, Duplicados, Faltantes, Errores)
- Botones finales: "Abrir reporte" (verde, disabled hasta completar), "Nuevo proceso" (gris)

**Estados:**
| Botón | Inicial | Procesando | Completado |
|-------|---------|-----------|-----------|
| Procesar PDFs | Normal | Disabled "Procesando..." | Normal |
| Abrir reporte | Disabled | Disabled | Normal |
| Nuevo proceso | Disabled | Disabled | Normal |

---

## 7. Código de Barra

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│  ▌ FacturaPDF                                                                        │
│                                                                                      │
│  ┌──────────────────────────────────────────────────────────────────────────────┐   │
│  │ [Seleccionar PDFs]    3 archivos seleccionados: fact1.pdf, fact2.pdf,...    │   │
│  │  azul acción                                                                  │   │
│  └──────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                      │
│  ┌──────────────────────────────────────────────────────────────────────────────┐   │
│  │ ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░  50%                  │   │
│  │ Listo                                                                          │   │
│  │                                                             [Procesar PDFs]   │   │
│  │                                                               azul acción      │   │
│  │                                                                              │   │
│  │  ┌───────────────────────────────────────────────────────────────────────┐   │   │
│  │  │ Producto Excel              │ Cantidad │ Código                       │   │   │
│  │  ├─────────────────────────────┼──────────┼──────────────────────────────┤   │   │
│  │  │ Codo IPS de ½' x 90°       │    8     │ COD-001                      │   │   │
│  │  │ Tubo IPS de ¾'             │    4     │ COD-045                      │   │   │
│  │  │ Válvula de media           │    2     │ REVISAR                      │   │   │
│  │  └─────────────────────────────┴──────────┴──────────────────────────────┘   │   │
│  │                                                                              │   │
│  └──────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                      │
│  [Exportar a Descargas]                                   15 resultados              │
│   verde confirmar / disabled                                                        │
└─────────────────────────────────────────────────────────────────────────────────────┘
        1200 x 700px  |  Mínimo 900 x 500px
```

**Elementos del diseño:**
- Barra acento marrón (#A0522D) en header
- Botón "Seleccionar PDFs" azul, label con nombres de archivos
- Barra de progreso marrón, label de estado, botón "Procesar PDFs" azul
- Tabla (Treeview) con estilo oscuro unificado:
  - Fondo filas: #2b2b2b
  - Texto filas: #ffffff
  - Fondo headers: #333333
  - Selección: #2e7d32 (verde)
- Columna Código puede mostrar "REVISAR" cuando el match es dudoso
- Botón "Exportar a Descargas" verde, disabled hasta tener resultados

---


## Resumen del Sistema de Diseño

```
┌─────────────────────────────────────────────────────────────┐
│               SISTEMA DE DISEÑO — FERRE CLICK               │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  FONDO PRINCIPAL      #1A1D23                                │
│  FONDO SECUNDARIO     #2b2b2b                                │
│  TEXTO PRINCIPAL      #ffffff                                │
│  TEXTO SECUNDARIO     #8899AA                                │
│  BORDES               #444444                                │
│                                                              │
│  ACENTOS:                                                    │
│    Azul  (POS)        #1E4D7A  → hover  #2A6BAA             │
│    Verde (Cotizador)  #1A6B4A  → hover  #2A8A5C             │
│    Morado (Nota)      #6B2F7A  → hover  #8A3FA0             │
│    Ámbar (PDFs)       #6B5A1A  → hover  #8A752A             │
│    Marrón (Barra)     #A0522D  → hover  #CD853F             │
│                                                              │
│  CONFIRMAR            #2ECC71  → hover  #27AE60             │
│  CANCELAR             #E74C3C  → hover  #C0392B             │
│  ACCIÓN               #1E4D7A  → hover  #2A6BAA             │
│  PELIGRO              #B03A2E  → hover  #7B241C             │
│  NEUTRO               #4D4D4D  → hover  #666666             │
│                                                              │
│  TABLAS:                                                     │
│    Header              #333333                                │
│    Filas               #1e1e1e / #252525                     │
│    Egresos             #ff6666                                │
│    Selección           #2e7d32                                │
│                                                              │
│  ESQUINAS:            10px (botones), 14px (frames)          │
│  SOMBRAS:             No                                     │
│  FUENTE:              Segoe UI (system)                      │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

| Módulo | Acento | Ventana | Modo |
|--------|--------|---------|------|
| Lanzador | Múltiple (1 por card) | 620x700 | Oscuro |
| Caja Tienda | Azul #1E4D7A | 1400x800 | Oscuro |
| Cotizador IPS | Verde #1A6B4A | 700x650 | Oscuro |
| Nota a Excel | Morado #6B2F7A | 700x600 | Oscuro |
| Lector PDFs | Ámbar #6B5A1A | 800x700 | Oscuro |
| Código Barra | Marrón #A0522D | 1200x700 | Oscuro |

