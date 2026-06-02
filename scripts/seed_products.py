"""
Script para migrar datos legacy a Catalog Service.
Lee lista.xlsx y productos.xlsx, mapea campos y envía cada fila como producto vía API REST.

Uso:
    python -m scripts.seed_products              # dry-run (solo lectura)
    python -m scripts.seed_products --execute    # ejecuta importación real contra la API
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from dataclasses import dataclass
from typing import Any

try:
    import httpx
except ImportError:  # pragma: no cover
    httpx = None  # type: ignore[assignment]

try:
    import openpyxl
except ImportError:  # pragma: no cover
    openpyxl = None  # type: ignore[assignment]

API_BASE = os.getenv("CATALOG_API_URL", "http://localhost:8002")
BATCH_SIZE = int(os.getenv("SEED_BATCH_SIZE", "50"))

# ──────────────────────────────────────────────
# Data classes
# ──────────────────────────────────────────────


@dataclass
class LegacyRow:
    """Representa una fila normalizada de cualquiera de los Excels legacy."""

    product_name: str
    price: float
    source: str  # "lista" o "productos"

    # campos de lista.xlsx
    qty_per_pouch: int = 0
    qty_per_bulk: int = 0

    # campos de productos.xlsx
    legacy_id: int | None = None
    brand: str | None = None
    unit: str | None = None
    stock_qty: int = 0
    category: str | None = None
    barcode: str | None = None

    def to_api_payload(self) -> dict[str, Any]:
        """Convierte al payload que espera POST /api/v1/products/import."""
        return {
            "name": self.product_name,
            "brand": self.brand,
            "price": self.price,
            "unit": self.unit,
            "stock_qty": self.stock_qty,
            "category": self.category,
            "barcode": self.barcode,
            "qty_per_pouch": self.qty_per_pouch if self.qty_per_pouch > 0 else None,
            "qty_per_bulk": self.qty_per_bulk if self.qty_per_bulk > 0 else None,
            "legacy_id": self.legacy_id,
            "source": self.source,
        }

    def dedup_key(self) -> str:
        """Clave para deduplicación (nombre normalizado)."""
        return self.product_name.upper().strip()


# ──────────────────────────────────────────────
# Readers
# ──────────────────────────────────────────────


def read_lista_xlsx(path: str) -> list[LegacyRow]:
    """Lee lista.xlsx y retorna filas normalizadas."""
    if openpyxl is None:
        print("ERROR: openpyxl no está instalado. Ejecute: pip install openpyxl")
        sys.exit(1)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    if ws is None:
        print(f"ERROR: {path} no tiene hojas activas")
        sys.exit(1)

    rows: list[LegacyRow] = []
    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        try:
            # Columnas: PRODUCTO, CANTIDAD POR BOLSITA, CANTIDAD POR BOLSÓN, PRECIO
            producto = row[0]
            qty_pouch = row[1]
            qty_bulk = row[2]
            price = row[3]
        except IndexError:
            continue

        name = _clean_str(producto)
        if not name:
            continue

        rows.append(
            LegacyRow(
                product_name=name,
                price=_to_float(price),
                qty_per_pouch=_to_int(qty_pouch),
                qty_per_bulk=_to_int(qty_bulk),
                source="lista",
            )
        )

    wb.close()
    return rows


def read_productos_xlsx(path: str) -> list[LegacyRow]:
    """Lee productos.xlsx y retorna filas normalizadas."""
    if openpyxl is None:
        print("ERROR: openpyxl no está instalado. Ejecute: pip install openpyxl")
        sys.exit(1)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    if ws is None:
        print(f"ERROR: {path} no tiene hojas activas")
        sys.exit(1)

    rows: list[LegacyRow] = []
    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        try:
            # Columnas: ID, PRODUCTO, MARCA, UNIDAD, CANTIDAD, PRECIO, CATEGORÍA, CÓDIGO
            legacy_id = row[0]
            producto = row[1]
            marca = row[2]
            unidad = row[3]
            cantidad = row[4]
            price = row[5]
            categoria = row[6]
            codigo = row[7]
        except IndexError:
            continue

        name = _clean_str(producto)
        if not name:
            continue

        rows.append(
            LegacyRow(
                product_name=name,
                price=_to_float(price),
                source="productos",
                legacy_id=_to_int(legacy_id),
                brand=_clean_str(marca),
                unit=_clean_str(unidad),
                stock_qty=_to_int(cantidad),
                category=_clean_str(categoria),
                barcode=_clean_str(codigo),
            )
        )

    wb.close()
    return rows


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────


def _clean_str(value: object) -> str | None:
    """Limpia un valor string, retorna None si está vacío."""
    if value is None:
        return None
    s = str(value).strip()
    return s if s else None


def _to_float(value: object) -> float:
    """Convierte a float con manejo seguro de None."""
    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0


def _to_int(value: object) -> int:
    """Convierte a int con manejo seguro de None."""
    try:
        return int(value or 0)
    except (ValueError, TypeError):
        return 0


# ──────────────────────────────────────────────
# Deduplication
# ──────────────────────────────────────────────


def deduplicate(rows: list[LegacyRow]) -> list[LegacyRow]:
    """Deduplica por nombre de producto.

    Estrategia:
    - Si un mismo nombre aparece en ambos Excels, se queda la versión de
      ``productos.xlsx`` (más rica en campos) y se complementan los campos
      de bolsita/bolsón desde ``lista.xlsx``.
    """
    seen: dict[str, LegacyRow] = {}

    for r in rows:
        key = r.dedup_key()
        if key not in seen:
            seen[key] = r
            continue

        existing = seen[key]
        # Si el que estamos procesando es de "productos" -> reemplazar (más rico)
        if r.source == "productos":
            # Pero conservar qty_per_pouch y qty_per_bulk del que ya teníamos
            # si este vino de "lista" (que tiene esos datos)
            if existing.source == "lista":
                r.qty_per_pouch = r.qty_per_pouch or existing.qty_per_pouch
                r.qty_per_bulk = r.qty_per_bulk or existing.qty_per_bulk
            seen[key] = r
        elif r.source == "lista" and existing.source != "productos":
            # Si el existente no es de productos y este es lista, complementamos
            if not existing.qty_per_pouch:
                existing.qty_per_pouch = r.qty_per_pouch
            if not existing.qty_per_bulk:
                existing.qty_per_bulk = r.qty_per_bulk

    return list(seen.values())


# ──────────────────────────────────────────────
# API Import
# ──────────────────────────────────────────────


def build_import_payloads(rows: list[LegacyRow]) -> list[dict[str, Any]]:
    """Convierte todas las filas a payloads planos."""
    return [r.to_api_payload() for r in rows]


def import_products(
    payloads: list[dict[str, Any]],
    *,
    dry_run: bool = True,
    api_base: str = API_BASE,
    batch_size: int = BATCH_SIZE,
) -> int:
    """Envía productos vía API en batches.

    Retorna el número total de productos importados.
    En dry-run solo imprime estadísticas sin llamar a la API.
    """
    total = len(payloads)
    if total == 0:
        print("  [i] No hay productos para importar.")
        return 0

    source_counts: dict[str, int] = {}
    for p in payloads:
        src = p.get("source", "unknown")
        source_counts[src] = source_counts.get(src, 0) + 1

    print(f"\n  Productos a importar: {total}")
    for src, count in sorted(source_counts.items()):
        print(f"    - {src}: {count}")

    if dry_run:
        print("\n  [DRY-RUN] No se enviaron datos a la API.")
        print("  Para ejecutar la importación real, use: --execute")
        return 0

    if httpx is None:
        print("ERROR: httpx no está instalado. Ejecute: pip install httpx")
        sys.exit(1)

    # ── Enviar en batches usando el endpoint de import masivo ──
    imported_total = 0
    url = f"{api_base.rstrip('/')}/api/v1/products/import"
    headers = {"Content-Type": "application/json"}

    print(f"\n  Enviando a {url} en batches de {batch_size}...")

    for start in range(0, total, batch_size):
        batch = payloads[start : start + batch_size]
        batch_num = start // batch_size + 1
        total_batches = (total + batch_size - 1) // batch_size

        print(f"\n    Batch {batch_num}/{total_batches} ({len(batch)} productos)...")

        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(url, json=batch, headers=headers)
        except httpx.RequestError as exc:
            print(f"    [ERROR] Error de conexión en batch {batch_num}: {exc}")
            continue

        if response.status_code == 201:
            data = response.json()
            imported = data.get("imported", len(batch))
            imported_total += imported
            print(f"    [OK] Importados: {imported}")
        else:
            print(
                f"    [ERROR] HTTP {response.status_code} en batch {batch_num}: "
                f"{response.text[:200]}"
            )

        # Pausa breve entre batches para no saturar
        time.sleep(0.2)

    return imported_total


# ──────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Migrar datos de catálogo legacy (Excel) al Catalog Service.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Ejemplos:\n"
            "  python -m scripts.seed_products           # dry-run\n"
            "  python -m scripts.seed_products --execute  # importación real\n"
            "  python -m scripts.seed_products --execute --batch-size 100\n"
        ),
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        dest="execute",
        default=False,
        help="Ejecuta la importación real contra la API (por defecto es dry-run)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=BATCH_SIZE,
        dest="batch_size",
        help=f"Tamaño del batch (default: {BATCH_SIZE})",
    )
    parser.add_argument(
        "--api-url",
        type=str,
        default=API_BASE,
        dest="api_url",
        help=f"Base URL del Catalog Service (default: {API_BASE})",
    )
    parser.add_argument(
        "--lista-path",
        type=str,
        default=None,
        dest="lista_path",
        help="Ruta alternativa a lista.xlsx",
    )
    parser.add_argument(
        "--productos-path",
        type=str,
        default=None,
        dest="productos_path",
        help="Ruta alternativa a productos.xlsx",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    # ── Rutas a los Excels legacy ──
    legacy_base = os.getenv(
        "LEGACY_DATA_PATH",
        "c:/Users/Usuario/Documents/Trabajos/codigo/sistema-para-probar",
    )
    lista_path = args.lista_path or os.path.join(legacy_base, "contador-bolsones", "lista.xlsx")
    productos_path = args.productos_path or os.path.join(
        legacy_base, "codigo-de-barra", "productos.xlsx"
    )

    dry_run = not args.execute
    mode_label = "[DRY-RUN] solo lectura" if dry_run else "[EXEC] EJECUCION REAL"

    print("=" * 60)
    print(f"  Migracion de Catalogo Legacy - {mode_label}")
    print("=" * 60)

    # ── Validar que los archivos existen ──
    missing = []
    if not os.path.isfile(lista_path):
        missing.append(lista_path)
    if not os.path.isfile(productos_path):
        missing.append(productos_path)

    if missing:
        print("\n[ERROR] No se encontraron los siguientes archivos:")
        for p in missing:
            print(f"   - {p}")
        print("\n   Verifique las rutas o use --lista-path / --productos-path")
        return 1

    # ── Leer lista.xlsx ──
    print(f"\n[FILE] Leyendo: {lista_path}")
    lista_rows = read_lista_xlsx(lista_path)
    print(f"   -> {len(lista_rows)} productos encontrados")

    # ── Leer productos.xlsx ──
    print(f"\n[FILE] Leyendo: {productos_path}")
    prod_rows = read_productos_xlsx(productos_path)
    print(f"   -> {len(prod_rows)} productos encontrados")

    # ── Combinar ──
    all_rows = lista_rows + prod_rows
    print(f"\n[MERGE] Total bruto: {len(all_rows)}")

    # ── Deduplicar ──
    unique_rows = deduplicate(all_rows)
    duplicates = len(all_rows) - len(unique_rows)
    print(
        f"   -> {len(unique_rows)} unicos despues de deduplicar "
        f"({duplicates} duplicados eliminados)"
    )

    # ── Mostrar distribución ──
    print("\n[STATS] Distribucion por origen:")
    source_dist: dict[str, int] = {}
    for r in unique_rows:
        source_dist[r.source] = source_dist.get(r.source, 0) + 1
    for src, count in sorted(source_dist.items()):
        print(f"   - {src}: {count}")
    print(f"\n   (Total unicos: {len(unique_rows)})")

    # ── Construir payloads ──
    payloads = build_import_payloads(unique_rows)

    # ── Importar ──
    imported = import_products(
        payloads,
        dry_run=dry_run,
        api_base=args.api_url,
        batch_size=args.batch_size,
    )

    # ── Resumen final ──
    print()
    print("=" * 60)
    if dry_run:
        print("  [OK] Dry-run completado. Ningun dato fue modificado.")
        print("  Para importar ejecute: python -m scripts.seed_products --execute")
    else:
        print(f"  [OK] Importacion completada: {imported} productos importados.")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
