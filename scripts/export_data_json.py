"""
Exporta datos de SQLite local a archivos JSON para migrar al VPS.

Uso: python scripts/export_data_json.py

Genera en data/:
  - products.json
  - clients.json
  - users.json
  - roles.json
  - vendor_mappings.json
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import date, datetime

DB_PATH = "ferreclick.db"
OUT_DIR = "data"

PRODUCT_COLS = "id, name, brand, price, unit, stock_qty, category, barcode, qty_per_pouch, qty_per_bulk, legacy_id, source, is_active, created_at, updated_at"  # noqa: E501
CLIENT_COLS = "id, name, document_id, phone, email, address, notes, is_active, created_at, updated_at, legacy_id"  # noqa: E501
USER_COLS = "id, username, email, full_name, hashed_password, role_id, is_active, created_at, updated_at"  # noqa: E501
ROLE_COLS = "id, name, description, is_active, created_at, updated_at"
VENDOR_COLS = "id, code, name, zone, name_patterns, is_active, created_at, updated_at"

TABLES = {
    "products": PRODUCT_COLS,
    "clients": CLIENT_COLS,
    "users": USER_COLS,
    "roles": ROLE_COLS,
    "vendor_mappings": VENDOR_COLS,
}


def _serialize(val):
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    return val


def export_table(conn: sqlite3.Connection, name: str, columns: str) -> list[dict]:
    rows = conn.execute(f"SELECT {columns} FROM {name}").fetchall()
    col_list = [c.strip() for c in columns.split(",")]
    result = []
    for row in rows:
        result.append({col: _serialize(val) for col, val in zip(col_list, row)})
    print(f"  {name}: {len(result)} filas")
    return result


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    for table, cols in TABLES.items():
        data = export_table(conn, table, cols)
        path = os.path.join(OUT_DIR, f"{table}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    conn.close()
    print(f"\nOK - Datos exportados a {OUT_DIR}/")
    total = sum(
        len(json.load(open(os.path.join(OUT_DIR, f"{t}.json"), encoding="utf-8")))
        for t in TABLES
    )
    print(f"   Total: {total} registros en {len(TABLES)} archivos")


if __name__ == "__main__":
    main()
