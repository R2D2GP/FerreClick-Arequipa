from __future__ import annotations

from typing import Any

import httpx

from ui.config import service_url
from ui.fingerprint import get_fingerprint_components, get_machine_fingerprint


class ApiClient:
    def __init__(self, base_url: str | None = None):
        self._AUTH_URL = base_url or service_url("AUTH", 8001)
        self._CATALOG_URL = service_url("CATALOG", 8002)
        self._POS_URL = service_url("POS", 8003)
        self._QUOTING_URL = service_url("QUOTING", 8004)
        self._DOCS_URL = service_url("DOCS_READER", 8005)
        self._BARCODE_URL = service_url("DOCS_BARCODE", 8006)
        self.token: str | None = None
        self._refresh_token: str | None = None
        self._client = httpx.Client(base_url=self._AUTH_URL, timeout=30)
        self._fingerprint_hash = get_machine_fingerprint()
        self._fingerprint_components = get_fingerprint_components()

    _REFRESH_PATH = "/api/v1/auth/refresh"

    def _headers(self) -> dict[str, str]:
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        headers["X-Machine-Fingerprint"] = self._fingerprint_hash
        return headers

    def _send(self, method: str, path: str, **kwargs) -> httpx.Response:
        r = self._client.request(method, path, headers=self._headers(), **kwargs)

        if r.status_code == 401 and self._refresh_token and path != self._REFRESH_PATH:
            refresh_r = self._client.post(
                self._REFRESH_PATH,
                json={"refresh_token": self._refresh_token},
            )
            if refresh_r.is_success:
                data = refresh_r.json()
                self.token = data["access_token"]
                r = self._client.request(method, path, headers=self._headers(), **kwargs)

        if r.status_code == 422:
            raise Exception(
                "Datos inv\u00e1lidos enviados al servidor. "
                "Revise los campos e intente nuevamente."
            )

        r.raise_for_status()
        return r

    def _get(self, path: str, **kwargs) -> Any:
        return self._send("GET", path, **kwargs).json()

    def _post(self, path: str, data: dict | None = None, **kwargs) -> Any:
        return self._send("POST", path, json=data, **kwargs).json()

    def _put(self, path: str, data: dict | None = None, **kwargs) -> Any:
        return self._send("PUT", path, json=data, **kwargs).json()

    def _delete(self, path: str, **kwargs) -> Any:
        return self._send("DELETE", path, **kwargs).json()

    def login(self, username: str, password: str) -> dict[str, Any]:
        r = self._client.post(
            "/api/v1/auth/login",
            json={
                "username": username,
                "password": password,
                "fingerprint_hash": self._fingerprint_hash,
                "fingerprint_mac": self._fingerprint_components.get("mac", ""),
                "fingerprint_disk": self._fingerprint_components.get("disk", ""),
                "fingerprint_board": self._fingerprint_components.get("board", ""),
            },
        )
        r.raise_for_status()
        data = r.json()
        self.token = data["access_token"]
        self._refresh_token = data.get("refresh_token")
        return data

    def list_users(self) -> list[dict[str, str]]:
        r = self._send("GET", f"{self._AUTH_URL}/api/v1/auth/users")
        return r.json() if r.status_code == 200 else []

    def register(self, username: str, password: str, full_name: str) -> dict[str, Any]:
        r = self._client.post(
            "/api/v1/auth/register",
            json={"username": username, "password": password, "full_name": full_name},
        )
        r.raise_for_status()
        return r.json()

    def refresh_token(self, refresh_token: str) -> dict[str, Any]:
        r = self._client.post(
            self._REFRESH_PATH,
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
        r = self._send(
            "GET",
            f"{self._POS_URL}/api/v1/movements/report/pdf"
            f"?date_from={date_from}&date_to={date_to}",
        )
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
        fname = os.path.basename(filepath)
        files = {"file": (fname, open(filepath, "rb"), "application/pdf")}
        data = {"original_filename": fname}
        r = self._send(
            "POST",
            f"{self._DOCS_URL}/api/v1/docs/upload",
            files=files,
            data=data,
            timeout=30,
        )
        return r.json()

    def process_docs(self) -> dict:
        r = self._send("POST", f"{self._DOCS_URL}/api/v1/docs/process", timeout=30)
        return r.json()

    def get_docs(self, skip: int = 0, limit: int = 100) -> dict:
        r = self._send(
            "GET",
            f"{self._DOCS_URL}/api/v1/docs?skip={skip}&limit={limit}",
            timeout=10,
        )
        return r.json()

    def get_doc(self, doc_id: str) -> dict:
        r = self._send("GET", f"{self._DOCS_URL}/api/v1/docs/{doc_id}", timeout=10)
        return r.json()

    def delete_doc(self, doc_id: str) -> None:
        self._send("DELETE", f"{self._DOCS_URL}/api/v1/docs/{doc_id}", timeout=10)

    def clear_all_docs(self) -> dict:
        r = self._send("POST", f"{self._DOCS_URL}/api/v1/docs/clear?confirm=true", timeout=15)
        return r.json()

    def export_docs(self) -> bytes:
        r = self._send("GET", f"{self._DOCS_URL}/api/v1/docs/export", timeout=15)
        return r.content

    # ── Vendor Mappings API (port 8005) ────────────────────────────────

    def get_vendors(self) -> list[dict]:
        r = self._send("GET", f"{self._DOCS_URL}/api/v1/vendors", timeout=10)
        return r.json()

    def create_vendor(self, code: str, name: str, zone: str = "") -> dict:
        payload = {"code": code, "name": name}
        if zone:
            payload["zone"] = zone
        r = self._send(
            "POST",
            f"{self._DOCS_URL}/api/v1/vendors",
            json=payload,
            timeout=10,
        )
        return r.json()

    def update_vendor(self, code: str, name: str, zone: str = "") -> dict:
        payload = {"name": name}
        if zone:
            payload["zone"] = zone
        r = self._send(
            "PUT",
            f"{self._DOCS_URL}/api/v1/vendors/{code}",
            json=payload,
            timeout=10,
        )
        return r.json()

    def delete_vendor(self, code: str) -> None:
        self._send("DELETE", f"{self._DOCS_URL}/api/v1/vendors/{code}", timeout=10)

    # ── Barcode API (port 8006) ────────────────────────────────────────

    _BARCODE_URL = "http://localhost:8006"

    def upload_invoice(self, filepath: str) -> dict:
        import os
        files = {"file": (os.path.basename(filepath), open(filepath, "rb"), "application/pdf")}
        r = self._send(
            "POST",
            f"{self._BARCODE_URL}/api/v1/barcode/upload",
            files=files,
        )
        return r.json()

    def process_invoice(self, invoice_id: str) -> dict:
        r = self._send(
            "POST",
            f"{self._BARCODE_URL}/api/v1/barcode/process/{invoice_id}",
        )
        return r.json()

    def process_all_invoices(self) -> dict:
        r = self._send(
            "POST",
            f"{self._BARCODE_URL}/api/v1/barcode/process-all",
        )
        return r.json()

    def get_invoices(self, skip: int = 0, limit: int = 20) -> dict:
        r = self._send(
            "GET",
            f"{self._BARCODE_URL}/api/v1/barcode?skip={skip}&limit={limit}",
        )
        return r.json()

    def get_invoice(self, invoice_id: str) -> dict:
        r = self._send(
            "GET",
            f"{self._BARCODE_URL}/api/v1/barcode/{invoice_id}",
        )
        return r.json()

    def delete_invoice(self, invoice_id: str) -> None:
        self._send(
            "DELETE",
            f"{self._BARCODE_URL}/api/v1/barcode/{invoice_id}",
        )

    def export_invoice(self, invoice_id: str) -> bytes:
        r = self._send(
            "POST",
            f"{self._BARCODE_URL}/api/v1/barcode/export/{invoice_id}",
        )
        return r.content

    def export_all_invoices(self) -> bytes:
        r = self._send(
            "POST",
            f"{self._BARCODE_URL}/api/v1/barcode/export-all",
        )
        return r.content

    # ── Quoting API (port 8004) ──────────────────────────────────────────

    _QUOTING_URL = "http://localhost:8004"

    def normalize_quote(self, text: str) -> dict:
        r = self._send(
            "POST",
            f"{self._QUOTING_URL}/api/v1/quotes/normalize",
            json={"texto": text},
        )
        return r.json()

    def process_quote(self, text: str, mode: str = "auto") -> dict:
        r = self._send(
            "POST",
            f"{self._QUOTING_URL}/api/v1/quotes/process",
            json={"texto": text, "mode": mode},
        )
        return r.json()

    def process_nota_text(self, text: str) -> dict:
        r = self._send(
            "POST",
            f"{self._QUOTING_URL}/api/v1/quotes/process-nota",
            json={"texto": text, "mode": "nota"},
        )
        return r.json()

    def process_and_create_quote(self, text: str, mode: str = "auto") -> dict:
        r = self._send(
            "POST",
            f"{self._QUOTING_URL}/api/v1/quotes/process-and-create",
            json={"texto": text, "mode": mode},
        )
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
        r = self._send(
            "POST",
            f"{self._QUOTING_URL}/api/v1/quotes/create-from-process",
            json=body,
        )
        return r.json()

    def get_quotes(
        self, skip: int = 0, limit: int = 20, type_filter: str | None = None
    ) -> dict:
        params = f"skip={skip}&limit={limit}"
        if type_filter:
            params += f"&type={type_filter}"
        r = self._send(
            "GET",
            f"{self._QUOTING_URL}/api/v1/quotes?{params}",
        )
        return r.json()

    def get_quote(self, quote_id: int) -> dict:
        r = self._send(
            "GET",
            f"{self._QUOTING_URL}/api/v1/quotes/{quote_id}",
        )
        return r.json()

    def delete_quote(self, quote_id: int) -> None:
        self._send(
            "DELETE",
            f"{self._QUOTING_URL}/api/v1/quotes/{quote_id}",
        )

    def export_quote(self, quote_id: str) -> bytes:
        r = self._send(
            "POST",
            f"{self._QUOTING_URL}/api/v1/quotes/{quote_id}/export",
        )
        return r.content
