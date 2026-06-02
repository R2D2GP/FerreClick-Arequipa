"""
Seed local: lee lista-final.xlsx y productos-final.xlsx, escribe directo en ferreclick.db.

Uso:
    python -m scripts.seed_products_local
"""

from __future__ import annotations

import os
import sqlite3
import sys
import uuid
from datetime import datetime

try:
    import openpyxl
except ImportError:
    print("ERROR: openpyxl no está instalado. Ejecute: pip install openpyxl")
    sys.exit(1)

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ferreclick.db")
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTA_PATH = os.path.join(BASE_DIR, "lista-final.xlsx")
PRODUCTOS_PATH = os.path.join(BASE_DIR, "productos-final.xlsx")


def clean_str(value: object) -> str | None:
    if value is None:
        return None
    s = str(value).strip()
    return s if s else None


def to_float(value: object) -> float:
    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0


def to_int(value: object) -> int:
    try:
        return int(value or 0)
    except (ValueError, TypeError):
        return 0


def read_lista(path: str) -> list[dict]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows: list[dict] = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        name = clean_str(row[0])
        if not name:
            continue
        rows.append({
            "name": name,
            "brand": "IPS",
            "price": to_float(row[3]),
            "barcode": clean_str(row[4]),
            "qty_per_pouch": to_int(row[1]) or None,
            "qty_per_bulk": to_int(row[2]) or None,
            "stock_qty": 0,
            "source": "manual",
        })
    wb.close()
    return rows


def read_productos(path: str) -> list[dict]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows: list[dict] = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        name = clean_str(row[1])
        if not name:
            continue
        rows.append({
            "name": name,
            "brand": clean_str(row[2]),
            "price": to_float(row[5]),
            "barcode": clean_str(row[7]),
            "unit": clean_str(row[3]),
            "stock_qty": to_int(row[4]),
            "category": clean_str(row[6]),
            "source": "manual",
        })
    wb.close()
    return rows


def insert_products(conn: sqlite3.Connection, products: list[dict], label: str):
    now = datetime.now().isoformat()
    cursor = conn.cursor()
    inserted = 0
    for p in products:
        pid = uuid.uuid4().hex
        cursor.execute(
            """INSERT INTO products
               (id, name, brand, price, barcode, qty_per_pouch, qty_per_bulk,
                unit, stock_qty, category, source, is_active, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)""",
            (
                pid,
                p["name"],
                p.get("brand"),
                p["price"],
                p.get("barcode"),
                p.get("qty_per_pouch"),
                p.get("qty_per_bulk"),
                p.get("unit"),
                p.get("stock_qty", 0),
                p.get("category"),
                p["source"],
                now,
                now,
            ),
        )
        inserted += 1
    conn.commit()
    print(f"  [OK] {label}: {inserted} productos insertados")


def main() -> int:
    print("=" * 60)
    print("  Seed local de productos - ferreclick.db")
    print("=" * 60)

    missing = []
    if not os.path.isfile(LISTA_PATH):
        missing.append(LISTA_PATH)
    if not os.path.isfile(PRODUCTOS_PATH):
        missing.append(PRODUCTOS_PATH)
    if missing:
        print("\n[ERROR] No se encontraron los archivos:")
        for p in missing:
            print(f"   - {p}")
        return 1

    print(f"\n[DB] {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)

    conn.execute("""CREATE TABLE IF NOT EXISTS products (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        brand TEXT,
        price REAL DEFAULT 0,
        unit TEXT,
        stock_qty INTEGER DEFAULT 0,
        category TEXT,
        barcode TEXT,
        qty_per_pouch INTEGER,
        qty_per_bulk INTEGER,
        legacy_id INTEGER,
        source TEXT NOT NULL DEFAULT 'manual',
        is_active INTEGER DEFAULT 1,
        created_at TEXT,
        updated_at TEXT
    )""")
    conn.commit()

    cur = conn.execute("SELECT COUNT(*) FROM products")
    before = cur.fetchone()[0]
    print(f"  Productos antes del seed: {before}")

    conn.execute("DELETE FROM products")
    conn.commit()
    print("  Tabla products limpiada")

    print(f"\n[FILE] Leyendo: {LISTA_PATH}")
    lista_items = read_lista(LISTA_PATH)
    print(f"  -> {len(lista_items)} productos")

    print(f"\n[FILE] Leyendo: {PRODUCTOS_PATH}")
    prod_items = read_productos(PRODUCTOS_PATH)
    print(f"  -> {len(prod_items)} productos")

    print()
    insert_products(conn, lista_items, "lista-final.xlsx")

    insert_products(conn, prod_items, "productos-final.xlsx")

    cur = conn.execute("SELECT COUNT(*) FROM products")
    after = cur.fetchone()[0]
    cur = conn.execute("SELECT source, COUNT(*) FROM products GROUP BY source")
    dist = cur.fetchall()

    print(f"\n{'=' * 60}")
    print(f"  Seed completado: {after} productos en DB")
    print("  Distribucion por source:")
    for src, cnt in dist:
        print(f"    - {src}: {cnt}")
    print(f"{'=' * 60}")

    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
