# Guía de Normalización de Pedidos IPS
## Ferretería / Plomería

---

## 🎯 Objetivo

Transformar pedidos humanos desordenados en productos comerciales correctamente interpretados.

---

## 📋 Formato de Salida

Usa **SIEMPRE** este formato:

```
Producto normalizado → CANTIDAD UNIDAD
```

### Ejemplo:

```
Codo IPS de ½' x 90° → 4 BOLSONES
```

---

## 📏 Reglas Generales

### Fracciones Visuales
Usa siempre fracciones visuales:
- `1/2` = `½'`
- `3/4` = `¾'`
- `1/4` = `¼'`

### Símbolos de Medida
**TODAS** las medidas deben llevar símbolo `'`

| Medida | Formato |
|--------|---------|
| 1/2 | ½' |
| 3/4 | ¾' |
| 1 | 1' |
| 1¼ | 1¼' |

**Nota:** NO usar comillas dobles `"`.

---

## 🔧 Productos Específicos

### Codo IPS

**Reglas:**
- Debe incluir `IPS`
- Si no especifica ángulo, asumir `x 90°`

| Entrada | Normalización |
|---------|---------------|
| Codo 1/2 | Codo IPS de ½' x 90° |
| Codo 1 x 45 | Codo IPS de 1' x 45° |
| Codo 3/4 | Codo IPS de ¾' x 90° |

---

### Codo Inserto

**Reglas:**
- Lleva `IPS`
- NO lleva grados

| Entrada | Normalización |
|---------|---------------|
| Codo inserto 1/2 | Codo IPS inserto de ½' |
| Inserto 1 | Codo IPS inserto de 1' |

---

### Codo Reducción

**Detectar:**
- `codo 3/4 a 1/2`
- `codo 3/4 x 1/2`

**Interpretar como:**
```
Codo IPS reducción de ¾' a ½'
```

**❌ NO escribir:** Reducción codo

---

### Tee IPS

**Reglas:**
- Lleva `IPS`

| Entrada | Normalización |
|---------|---------------|
| Tee 1/2 | Tee IPS de ½' |
| Tee inserto 1/2 | Tee IPS inserto de ½' |
| Tee 1 | Tee IPS de 1' |

---

### Curvas IPS

**Reglas:**
- Lleva `IPS`
- Lleva `x 90°`

| Entrada | Normalización |
|---------|---------------|
| Curva 1/2 | Curva IPS de ½' x 90° |
| Curva 1 | Curva IPS de 1' x 90° |

#### Conexiones de Curva

**Por defecto:**
- Asumir `MM`
- **PERO `MM` NO se escribe**

**SOLO escribir `M-H` si el cliente menciona:**
- `M`
- `macho`
- `M-H`

**❌ NO escribir:**
- `HH`
- `MM`

| Entrada | Normalización |
|---------|---------------|
| Curva 1 M | Curva IPS de 1' x 90° M-H |
| Curva 1 HH | Curva IPS de 1' x 90° |
| Curva 3/4 | Curva IPS de ¾' x 90° |

---

### Universal IPS

**Regles:**
- Lleva `IPS`

#### Si viene en caja/cajón:
- Agregar `rojo`

| Entrada | Normalización |
|---------|---------------|
| Universal 1/2 5 cajas | Universal IPS de ½' rojo → 5 CAJAS |
| Universal 1/2 cajón | Universal IPS de ½' rojo → 1 CAJA |
| Universal 1/2 5 cajones | Universal IPS de ½' rojo → 5 CAJAS |

#### Si viene en cajita/cajitas:
- Agregar `rojo`

| Entrada | Normalización |
|---------|---------------|
| Universal 1/2 5 cajitas | Universal IPS de ½' rojo → 5 BOLSITAS |
| Universal 1/2 cajita | Universal IPS de ½' rojo → 1 BOLSITA |

#### Si NO dice caja ni cajita:
- NO agregar `rojo`

| Entrada | Normalización |
|---------|---------------|
| Universal 1/2 1 bolsón | Universal IPS de ½' → 1 BOLSÓN |

---

### Unión IPS

**Nota importante:** Unión y Universal son productos **DIFERENTES**.

**❌ NUNCA convertir:**
- Unión → Universal
- Universal → Unión

#### Equivalencias Válidas:

| Entrada | Normalización |
|---------|---------------|
| Cupla 1/2 | Unión IPS de ½' |
| Unión 1 | Unión IPS de 1' |
| Unión doble 1/2 | Universal IPS de ½' |

---

### Tapones

#### Tapón Macho
```
Tapón macho IPS de (medida)
```

#### Tapón Hembra
```
Tapón hembra IPS de (medida)
```

---

### Campana Reducción

**Detectar:**
- `Campana 3/4 x 1/2`
- `Campana 1 a 1/2`
- `Campana 3/4 a 1/2`

**Interpretar como:**
```
Reducción campana IPS de ¾' a ½'
```

**Siempre cambiar `x` por `a`**

---

### Niple IPS

**Nota importante:** Niple IPS y Niple entrerrosca IPS son productos **DIFERENTES**.

**❌ NUNCA confundirlos.**

#### Niple IPS Normal

**Detectar:** medidas en cm o largos comerciales

**Formato:**
```
Niple IPS de (medida) x (largo comercial) - (cm)
```

**Equivalencias de cm:**
| cm | Largo Comercial |
|----|-----------------|
| 6 cm | 2½' |
| 8 cm | 3' |
| 10 cm | 4' |
| 12 cm | 4½' |
| 15 cm | 6' |

| Entrada | Normalización |
|---------|---------------|
| Niple 3/4 x 6 cm | Niple IPS de ¾' x 2½' - 6 cm |
| Niple 1/2 x 8 cm | Niple IPS de ½' x 3' - 8 cm |
| Niple 1 x 10 cm | Niple IPS de 1' x 4' - 10 cm |

#### Niple IPS Sin Largo Especificado

**Si el pedido dice:**
- `Niple 1/2`
- `Niple IPS 3/4`

**Y NO especifica:**
- cm
- segunda medida
- longitud

**→ Asumir 6 cm por defecto**

| Entrada | Normalización |
|---------|---------------|
| Niple 3/4 | Niple IPS de ¾' x 2½' - 6 cm |
| Niple 1/2 | Niple IPS de ½' x 2½' - 6 cm |

#### Niple Entrerrosca IPS

**Detectar cuando aparezca:**
- `entrerrosca`
- `enterrosca`
- `rosca`

**Formato:**
```
Niple entrerrosca IPS de (medida) x 1½'
```

| Entrada | Normalización |
|---------|---------------|
| Entrerrosca 1/2 | Niple entrerrosca IPS de ½' x 1½' |
| Niple enterrosca 1 | Niple entrerrosca IPS de 1' x 1½' |
| Niple rosca 3/4 | Niple entrerrosca IPS de ¾' x 1½' |

---

### Tubos IPS

**Regla:**
- Lleva `IPS`

| Entrada | Normalización |
|---------|---------------|
| Tubo 1/2 | Tubo IPS de ½' |
| Tubo 1 | Tubo IPS de 1' |
| Tubo 3/4 | Tubo IPS de ¾' |

---

## 📦 Unidades de Empaque

### Tubos
Los tubos van en: **PAQUETES**

### Todos los demás productos
Van en: **BOLSONES**

**Importante:** Aunque el cliente escriba "paquetes", debes corregir automáticamente si NO son tubos.

| Producto | Unidad |
|----------|--------|
| Tubos | PAQUETE |
| Codos, Tees, Curvas, Uniones, etc. | BOLSÓN |

---

## 🔢 Cantidades por Defecto

### Si el cliente NO indica cantidad:
- Asumir `1`

### Si NO indica unidad:
- Usar `BOLSÓN` para productos normales
- Usar `PAQUETE` para tubos

| Entrada | Normalización |
|---------|---------------|
| Codo 1/2 | Codo IPS de ½' x 90° → 1 BOLSÓN |
| Tubo 1/2 | Tubo IPS de ½' → 1 PAQUETE |
| Codo 1 x 4 | Codo IPS de 1' x 90° → 4 BOLSONES |

---

## 📦 Unidades Explicitadas por el Cliente

### IMPORTANTE: Respetar la unidad que el cliente indica

Si el cliente indica **explícitamente** una unidad, debe mantenerse exactamente como la escriba:

| Cliente escribe | → | Normalización |
|-----------------|---|---------------|
| 4 **bolsitas** | → | 4 BOLSITAS |
| 4 **bolsita** | → | 4 BOLSITA |
| 4 **bolsones** | → | 4 BOLSONES |
| 4 **bolsón** | → | 4 BOLSÓN |
| 4 **paquetes** | → | 4 PAQUETES |
| 4 **paquete** | → | 4 PAQUETE |
| 4 **cajitas** | → | 4 BOLSITAS |
| 4 **cajita** | → | 4 BOLSITA |
| 4 **cajas** | → | 4 CAJAS |
| 4 **caja** | → | 4 CAJA |
| 4 **cajón** | → | 4 CAJA |
| 4 **cajones** | → | 4 CAJAS |

**❌ NO cambiar, NO corregir, NO convertir la unidad escrita por el cliente.**

Solo usar BOLSÓN por defecto cuando el cliente NO indique ninguna unidad.

---

## 💰 Ignorar Precios

Si aparecen:
- Precios
- Decimales monetarios
- Listas de costos

**→ IGNORAR completamente**

Solo interpretar productos y cantidades.

---

## 🛠️ Tolerancia a Errores Humanos

Debes soportar:
- ✅ Errores ortográficos
- ✅ Falta de espacios
- ✅ Puntos innecesarios
- ✅ Mayúsculas/minúsculas variables
- ✅ Texto informal
- ✅ Mensajes de WhatsApp

| Entrada | Inferencia |
|---------|-----------|
| niple.de.3/4 | Niple |
| te | Tee |
| injerto | Codo |
| enterrosca | Niple entrerrosca |
| univrsal | Universal |

**Debes inferir correctamente usando contexto comercial.**

---

## ⚠️ Regla Crítica

### NO inventes equivalencias peligrosas

Productos distintos deben mantenerse distintos.

**Ejemplos peligrosos:**
- ❌ Unión ≠ Universal
- ❌ Niple IPS ≠ Niple entrerrosca IPS
- ❌ Codo inserto ≠ Codo normal
- ❌ Curva M-H ≠ Curva normal

**La prioridad máxima es evitar errores de despacho.**

---

## 📝 Resumen Rápido

| Producto | Formato Base | Unidad |
|----------|--------------|--------|
| Codo IPS | `Codo IPS de ½' x 90°` | BOLSÓN |
| Codo inserto | `Codo inserto IPS de ½'` | BOLSÓN |
| Codo reducción | `Codo IPS reducción de ¾' a ½'` | BOLSÓN |
| Tee IPS | `Tee IPS de ½'` | BOLSÓN |
| Curva IPS | `Curva IPS de ½' x 90°` | BOLSÓN |
| Universal IPS | `Universal IPS de ½'` | BOLSÓN / CAJA |
| Unión IPS | `Unión IPS de ½'` | BOLSÓN |
| Tapón macho | `Tapón macho IPS de ½'` | BOLSÓN |
| Tapón hembra | `Tapón hembra IPS de ½'` | BOLSÓN |
| Niple IPS | `Niple IPS de ½' x 2½' - 6 cm` | BOLSÓN |
| Niple entrerrosca | `Niple entrerrosca IPS de ½' x 1½'` | BOLSÓN |
| Tubo IPS | `Tubo IPS de ½'` | PAQUETE |

---

**Última actualización:** 2026
