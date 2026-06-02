from __future__ import annotations

from typing import Any

import httpx


class ApiClient:
    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url
        self.token: str | None = None
        self._client = httpx.Client(base_url=base_url, timeout=30)

    _CATALOG_URL = "http://localhost:8002"
    _POS_URL = "http://localhost:8003"

    def _headers(self) -> dict[str, str]:
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _get(self, path: str, **kwargs) -> Any:
        r = self._client.get(path, headers=self._headers(), **kwargs)
        r.raise_for_status()
        return r.json()

    def _post(self, path: str, data: dict | None = None, **kwargs) -> Any:
        r = self._client.post(path, json=data, headers=self._headers(), **kwargs)
        r.raise_for_status()
        return r.json()

    def _put(self, path: str, data: dict | None = None, **kwargs) -> Any:
        r = self._client.put(path, json=data, headers=self._headers(), **kwargs)
        if r.status_code == 422:
            detail = r.text
            raise Exception(f"HTTP 422: {detail}")
        r.raise_for_status()
        return r.json()

    def _delete(self, path: str, **kwargs) -> Any:
        r = self._client.delete(path, headers=self._headers(), **kwargs)
        r.raise_for_status()
        return r.json()

    def login(self, username: str, password: str) -> dict[str, Any]:
        r = self._client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": password},
        )
        r.raise_for_status()
        data = r.json()
        self.token = data["access_token"]
        return data

    def register(self, username: str, password: str, full_name: str) -> dict[str, Any]:
        r = self._client.post(
            "/api/v1/auth/register",
            json={"username": username, "password": password, "full_name": full_name},
        )
        r.raise_for_status()
        return r.json()

    def refresh_token(self, refresh_token: str) -> dict[str, Any]:
        r = self._client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        r.raise_for_status()
        data = r.json()
        self.token = data["access_token"]
        return data

    # ── Product CRUD (Catalog Service → port 8002) ─────────────────────

    def get_products(
        self,
        skip: int = 0,
        limit: int = 20,
        category: str | None = None,
        source: str | None = None,
    ) -> dict:
        params = f"skip={skip}&limit={limit}"
        if category:
            params += f"&category={category}"
        if source:
            params += f"&source={source}"
        return self._get(f"{self._CATALOG_URL}/api/v1/products?{params}")

    def search_products(self, query: str, skip: int = 0, limit: int = 20) -> dict:
        from urllib.parse import quote
        url = (
            f"{self._CATALOG_URL}/api/v1/products/search"
            f"?q={quote(query)}&skip={skip}&limit={limit}"
        )
        return self._get(url)

    def create_product(self, data: dict) -> dict:
        return self._post(f"{self._CATALOG_URL}/api/v1/products", data)

    def update_product(self, product_id: int, data: dict) -> dict:
        return self._put(f"{self._CATALOG_URL}/api/v1/products/{product_id}", data)

    def delete_product(self, product_id: int) -> dict:
        return self._delete(f"{self._CATALOG_URL}/api/v1/products/{product_id}")

    # ── Movement (POS) CRUD (POS Service → port 8003) ──────────────────

    def get_movements(
        self,
        skip: int = 0,
        limit: int = 100,
        date_from: str | None = None,
        date_to: str | None = None,
        type: str | None = None,
        q: str | None = None,
    ) -> dict:
        params = f"skip={skip}&limit={limit}"
        if date_from:
            params += f"&date_from={date_from}"
        if date_to:
            params += f"&date_to={date_to}"
        if type:
            params += f"&type={type}"
        if q:
            from urllib.parse import quote
            params += f"&q={quote(q)}"
        return self._get(f"{self._POS_URL}/api/v1/movements?{params}")

    def get_movements_grouped(
        self,
        date_from: str | None = None,
        date_to: str | None = None,
        type: str | None = None,
    ) -> list:
        params = ""
        if date_from:
            params += f"date_from={date_from}"
        if date_to:
            params += f"&date_to={date_to}" if params else f"date_to={date_to}"
        if type:
            params += f"&type={type}" if params else f"type={type}"
        url = f"{self._POS_URL}/api/v1/movements/grouped"
        if params:
            url += f"?{params}"
        return self._get(url)

    def get_movement(self, movement_id: int) -> dict:
        return self._get(f"{self._POS_URL}/api/v1/movements/{movement_id}")

    def create_movement(self, data: dict) -> dict:
        return self._post(f"{self._POS_URL}/api/v1/movements", data)

    def update_movement(self, movement_id: int, data: dict) -> dict:
        return self._put(f"{self._POS_URL}/api/v1/movements/{movement_id}", data)

    def delete_movement(self, movement_id: int) -> dict:
        return self._delete(f"{self._POS_URL}/api/v1/movements/{movement_id}")

    def delete_date_group(self, date_group_id: str) -> dict:
        from urllib.parse import quote
        return self._delete(f"{self._POS_URL}/api/v1/movements/date/{quote(date_group_id)}")

    def reorder_movement(self, movement_id: int, new_order: int) -> dict:
        return self._put(
            f"{self._POS_URL}/api/v1/movements/{movement_id}/reorder",
            {"new_order": new_order},
        )

    def export_report_pdf(self, date_from: str, date_to: str) -> bytes:
        r = self._client.get(
            f"{self._POS_URL}/api/v1/movements/report/pdf?date_from={date_from}&date_to={date_to}",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.content

    def get_movement_report(self, date_from: str, date_to: str) -> dict:
        return self._get(
            f"{self._POS_URL}/api/v1/movements/report?date_from={date_from}&date_to={date_to}"
        )

    # ── Client CRUD (POS Service → port 8003) ──────────────────────────

    def get_clients(
        self, skip: int = 0, limit: int = 100, q: str | None = None
    ) -> dict:
        params = f"skip={skip}&limit={limit}"
        if q:
            from urllib.parse import quote
            params += f"&q={quote(q)}"
        return self._get(f"{self._POS_URL}/api/v1/clients?{params}")

    def get_client(self, client_id: str) -> dict:
        return self._get(f"{self._POS_URL}/api/v1/clients/{client_id}")

    def create_client(self, data: dict) -> dict:
        return self._post(f"{self._POS_URL}/api/v1/clients", data)

    def update_client(self, client_id: str, data: dict) -> dict:
        return self._put(f"{self._POS_URL}/api/v1/clients/{client_id}", data)

    def delete_client(self, client_id: str) -> dict:
        return self._delete(f"{self._POS_URL}/api/v1/clients/{client_id}")

    def import_clients(self, rows: list[dict]) -> dict:
        return self._post(f"{self._POS_URL}/api/v1/clients/import", {"rows": rows})

    def close(self):
        self._client.close()

    # ── Docs Reader API (port 8005) ─────────────────────────────────────

    _DOCS_URL = "http://localhost:8005"

    def upload_doc(self, filepath: str) -> dict:
        import os
        files = {"file": (os.path.basename(filepath), open(filepath, "rb"), "application/pdf")}
        r = self._client.post(
            f"{self._DOCS_URL}/api/v1/docs/upload",
            files=files,
            headers=self._headers(),
            timeout=30,
        )
        r.raise_for_status()
        return r.json()

    def process_docs(self) -> dict:
        r = self._client.post(
            f"{self._DOCS_URL}/api/v1/docs/process",
            headers=self._headers(),
            timeout=30,
        )
        r.raise_for_status()
        return r.json()

    def get_docs(self, skip: int = 0, limit: int = 0) -> dict:
        r = self._client.get(
            f"{self._DOCS_URL}/api/v1/docs?skip={skip}&limit={limit}",
            headers=self._headers(),
            timeout=10,
        )
        r.raise_for_status()
        return r.json()

    def get_doc(self, doc_id: str) -> dict:
        r = self._client.get(
            f"{self._DOCS_URL}/api/v1/docs/{doc_id}",
            headers=self._headers(),
            timeout=10,
        )
        r.raise_for_status()
        return r.json()

    def delete_doc(self, doc_id: str) -> None:
        r = self._client.delete(
            f"{self._DOCS_URL}/api/v1/docs/{doc_id}",
            headers=self._headers(),
            timeout=10,
        )
        r.raise_for_status()

    def clear_all_docs(self) -> dict:
        r = self._client.post(
            f"{self._DOCS_URL}/api/v1/docs/clear",
            headers=self._headers(),
            timeout=15,
        )
        r.raise_for_status()
        return r.json()

    def export_docs(self) -> bytes:
        r = self._client.get(
            f"{self._DOCS_URL}/api/v1/docs/export",
            headers=self._headers(),
            timeout=15,
        )
        r.raise_for_status()
        return r.content

    # ── Vendor Mappings API (port 8005) ────────────────────────────────

    def get_vendors(self) -> list[dict]:
        r = self._client.get(
            f"{self._DOCS_URL}/api/v1/vendors",
            headers=self._headers(),
            timeout=10,
        )
        r.raise_for_status()
        return r.json()

    def create_vendor(self, code: str, name: str, zone: str = "") -> dict:
        payload = {"code": code, "name": name}
        if zone:
            payload["zone"] = zone
        r = self._client.post(
            f"{self._DOCS_URL}/api/v1/vendors",
            json=payload,
            headers=self._headers(),
            timeout=10,
        )
        r.raise_for_status()
        return r.json()

    def update_vendor(self, code: str, name: str, zone: str = "") -> dict:
        payload = {"name": name}
        if zone:
            payload["zone"] = zone
        r = self._client.put(
            f"{self._DOCS_URL}/api/v1/vendors/{code}",
            json=payload,
            headers=self._headers(),
            timeout=10,
        )
        r.raise_for_status()
        return r.json()

    def delete_vendor(self, code: str) -> None:
        r = self._client.delete(
            f"{self._DOCS_URL}/api/v1/vendors/{code}",
            headers=self._headers(),
            timeout=10,
        )
        r.raise_for_status()

    # ── Barcode API (port 8006) ────────────────────────────────────────

    _BARCODE_URL = "http://localhost:8006"

    def upload_invoice(self, filepath: str) -> dict:
        import os
        files = {"file": (os.path.basename(filepath), open(filepath, "rb"), "application/pdf")}
        r = self._client.post(
            f"{self._BARCODE_URL}/api/v1/barcode/upload",
            files=files,
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def process_invoice(self, invoice_id: str) -> dict:
        r = self._client.post(
            f"{self._BARCODE_URL}/api/v1/barcode/process/{invoice_id}",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def process_all_invoices(self) -> dict:
        r = self._client.post(
            f"{self._BARCODE_URL}/api/v1/barcode/process-all",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def get_invoices(self, skip: int = 0, limit: int = 20) -> dict:
        r = self._client.get(
            f"{self._BARCODE_URL}/api/v1/barcode?skip={skip}&limit={limit}",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def get_invoice(self, invoice_id: str) -> dict:
        r = self._client.get(
            f"{self._BARCODE_URL}/api/v1/barcode/{invoice_id}",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def delete_invoice(self, invoice_id: str) -> None:
        r = self._client.delete(
            f"{self._BARCODE_URL}/api/v1/barcode/{invoice_id}",
            headers=self._headers(),
        )
        r.raise_for_status()

    def export_invoice(self, invoice_id: str) -> bytes:
        r = self._client.post(
            f"{self._BARCODE_URL}/api/v1/barcode/export/{invoice_id}",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.content

    def export_all_invoices(self) -> bytes:
        r = self._client.post(
            f"{self._BARCODE_URL}/api/v1/barcode/export-all",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.content

    # ── Quoting API (port 8004) ──────────────────────────────────────────

    _QUOTING_URL = "http://localhost:8004"

    def normalize_quote(self, text: str) -> dict:
        r = self._client.post(
            f"{self._QUOTING_URL}/api/v1/quotes/normalize",
            json={"texto": text},
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def process_quote(self, text: str, mode: str = "auto") -> dict:
        r = self._client.post(
            f"{self._QUOTING_URL}/api/v1/quotes/process",
            json={"texto": text, "mode": mode},
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def process_nota_text(self, text: str) -> dict:
        r = self._client.post(
            f"{self._QUOTING_URL}/api/v1/quotes/process-nota",
            json={"texto": text, "mode": "nota"},
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def process_and_create_quote(self, text: str, mode: str = "auto") -> dict:
        r = self._client.post(
            f"{self._QUOTING_URL}/api/v1/quotes/process-and-create",
            json={"texto": text, "mode": mode},
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def create_quote_from_process(
        self, text: str, mode: str, items: list[dict],
        total_items: int = 0, subtotal: float = 0.0,
        matched_count: int = 0, unmatched_count: int = 0,
        client_id: str | None = None,
        metadata_json: str | None = None,
    ) -> dict:
        body = {
            "texto": text,
            "mode": mode,
            "items": items,
            "total_items": total_items,
            "subtotal": subtotal,
            "matched_count": matched_count,
            "unmatched_count": unmatched_count,
        }
        if client_id is not None:
            body["client_id"] = client_id
        if metadata_json is not None:
            body["metadata_json"] = metadata_json
        r = self._client.post(
            f"{self._QUOTING_URL}/api/v1/quotes/create-from-process",
            json=body,
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def get_quotes(
        self, skip: int = 0, limit: int = 20, type_filter: str | None = None
    ) -> dict:
        params = f"skip={skip}&limit={limit}"
        if type_filter:
            params += f"&type={type_filter}"
        r = self._client.get(
            f"{self._QUOTING_URL}/api/v1/quotes?{params}",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def get_quote(self, quote_id: int) -> dict:
        r = self._client.get(
            f"{self._QUOTING_URL}/api/v1/quotes/{quote_id}",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.json()

    def delete_quote(self, quote_id: int) -> None:
        r = self._client.delete(
            f"{self._QUOTING_URL}/api/v1/quotes/{quote_id}",
            headers=self._headers(),
        )
        r.raise_for_status()

    def export_quote(self, quote_id: str) -> bytes:
        r = self._client.post(
            f"{self._QUOTING_URL}/api/v1/quotes/{quote_id}/export",
            headers=self._headers(),
        )
        r.raise_for_status()
        return r.content

