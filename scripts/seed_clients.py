import os
import sys

import httpx
import pandas as pd

API_URL = os.getenv("POS_API_URL", "http://localhost:8000/api/v1/clients/import")
EXCEL_PATH = os.getenv("CLIENTS_EXCEL", "clientes-final.xlsx")
BATCH_SIZE = 100


def load_clients(path: str) -> list[dict]:
    df = pd.read_excel(path)
    rows = []
    for _, row in df.iterrows():
        legacy_id = str(row.get("COD", "")).strip() if pd.notna(row.get("COD")) else None
        name = str(row.get("Señor(es)", "")).strip() if pd.notna(row.get("Señor(es)")) else ""
        address = str(row.get("Dirección", "")).strip() if pd.notna(row.get("Dirección")) else None
        phone = str(row.get("Teléfono", "")).strip() if pd.notna(row.get("Teléfono")) else None
        document_id = str(row.get("RUC / DNI", "")).strip() if pd.notna(row.get("RUC / DNI")) else None
        if not name:
            continue
        rows.append({
            "legacy_id": legacy_id,
            "name": name,
            "address": address,
            "phone": phone,
            "document_id": document_id,
        })
    return rows


def send_batch(token: str | None, rows: list[dict]) -> int:
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    resp = httpx.post(
        API_URL,
        json={"rows": rows},
        headers=headers,
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["created"]


def main():
    dry_run = "--execute" not in sys.argv
    token = None
    for arg in sys.argv[1:]:
        if arg.startswith("--token="):
            token = arg.split("=", 1)[1]

    script_dir = os.path.dirname(os.path.abspath(__file__))
    excel_path = os.path.join(script_dir, "..", EXCEL_PATH)
    if not os.path.exists(excel_path):
        alt = os.path.join(script_dir, "..", "services", "pos", EXCEL_PATH)
        if os.path.exists(alt):
            excel_path = alt
        else:
            print(f"Excel not found at {excel_path} or {alt}")
            sys.exit(1)

    print(f"Loading clients from {excel_path}...")
    rows = load_clients(excel_path)
    print(f"Loaded {len(rows)} client records")

    if dry_run:
        print("DRY RUN — pass --execute to import")
        print(f"Would send {len(rows)} records in batches of {BATCH_SIZE}")
        return

    total = 0
    for i in range(0, len(rows), BATCH_SIZE):
        batch = rows[i:i + BATCH_SIZE]
        created = send_batch(token, batch)
        total += created
        print(f"  Batch {i // BATCH_SIZE + 1}: {created} created")

    print(f"\nDone — {total} clients imported")


if __name__ == "__main__":
    main()
