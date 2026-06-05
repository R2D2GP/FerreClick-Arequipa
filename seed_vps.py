"""
Importa datos desde archivos JSON a PostgreSQL del VPS.

Uso en VPS: python seed_vps.py

Requiere:
  - .env.production con DATABASE_URL o variables DB_*
  - Archivos JSON en data/ (generados por scripts/export_data_json.py)
"""

from __future__ import annotations

import json
import os

from sqlalchemy import create_engine, text

DATA_DIR = "data"
ENV_FILE = ".env.production"


def _load_env():
    path = ENV_FILE
    if not os.path.isfile(path):
        print(f"⚠️  No se encuentra {ENV_FILE}, usando variables de entorno del sistema")
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip())


def _get_db_url() -> str:
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    user = os.getenv("DB_USER", "ferre")
    password = os.getenv("DB_PASSWORD", "")
    dbname = os.getenv("DB_NAME", "ferreclick")
    return f"postgresql://{user}:{password}@{host}:{port}/{dbname}"


def _import_table(engine, name: str, json_path: str):
    if not os.path.isfile(json_path):
        print(f"  ⏭️  {name}: archivo no encontrado ({json_path})")
        return 0

    with open(json_path, encoding="utf-8") as f:
        rows = json.load(f)

    if not rows:
        print(f"  ⏭️  {name}: vacío")
        return 0

    BOOLEAN_COLUMNS = {"is_active"}
    for row in rows:
        for col in BOOLEAN_COLUMNS:
            if col in row and isinstance(row[col], int):
                row[col] = bool(row[col])

    columns = list(rows[0].keys())
    placeholders = ", ".join([f":{c}" for c in columns])
    col_str = ", ".join(columns)

    with engine.begin() as conn:
        conn.execute(text(f"DELETE FROM {name}"))
        for row in rows:
            conn.execute(
                text(f"INSERT INTO {name} ({col_str}) VALUES ({placeholders})"),
                row,
            )

    print(f"  ✅ {name}: {len(rows)} filas importadas")
    return len(rows)


def main():
    _load_env()

    db_url = _get_db_url()
    print(f"🔌 Conectando a PostgreSQL: {db_url}")
    engine = create_engine(db_url)

    tables = [
        ("roles", "data/roles.json"),
        ("users", "data/users.json"),
        ("vendor_mappings", "data/vendor_mappings.json"),
        ("products", "data/products.json"),
        ("clients", "data/clients.json"),
    ]

    total = 0
    for name, path in tables:
        total += _import_table(engine, name, path)

    print(f"\n✅ Seed completado. {total} registros importados.")
    print("\n⚠️  Nota: Si es la primera ejecución, reinicia los servicios:")
    print("   docker compose -f docker-compose.prod.yml restart")


if __name__ == "__main__":
    main()
