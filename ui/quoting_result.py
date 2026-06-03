from __future__ import annotations

import os
import threading
from tkinter import filedialog

import customtkinter as ctk

from ui.client import ApiClient

ACCENT = "#1A6B4A"
ACCENT_HOVER = "#2A8A5C"

TYPE_DISPLAY = {
    "cotizador_ips": "Notas por bolsa/bols\u00f3n IPS",
    "nota_excel": "Notas de entrega Eximp Frereg",
}

RESULT_COLUMNS = [
    ("#", 1),
    ("Producto", 3),
    ("Solicitado", 1),
    ("Cant.", 1),
    ("Unidad", 1),
    ("P. Unit.", 2),
    ("P. Total", 2),
]


class QuotingResultFrame(ctk.CTkFrame):
    def __init__(
        self,
        parent: ctk.CTkFrame,
        client: ApiClient,
        app,
        quote: dict,
    ):
        super().__init__(parent)
        self.client = client
        self.app = app
        self.quote = quote
        self.quote_id = quote.get("id")
        self._row_widgets: list[dict] = []
        self._setup_ui()

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._create_header()
        self._create_items_table()
        self._create_summary()
        self._create_action_buttons()
        self._create_status_label()

    def _create_header(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=0, column=0, padx=20, pady=(20, 6), sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        accent = ctk.CTkFrame(bar, width=4, fg_color=ACCENT, corner_radius=0)
        accent.grid(row=0, column=0, rowspan=3, sticky="ns", padx=(0, 10))

        quote_id = self.quote.get("id", "")
        quote_type = TYPE_DISPLAY.get(
            self.quote.get("type", ""), self.quote.get("type", "")
        )
        created_at = self._format_date(self.quote.get("created_at", ""))
        status = self.quote.get("status", "")
        status_display = "Completada" if status == "completed" else status

        ctk.CTkLabel(
            bar,
            text=f"Cotizaci\u00f3n #{quote_id}",
            font=("Segoe UI", 17, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=1, padx=(0, 10), pady=(10, 2), sticky="w")

        ctk.CTkLabel(
            bar,
            text=f"{quote_type}  |  {created_at}",
            font=("Segoe UI", 11),
            text_color="#8899AA",
        ).grid(row=1, column=1, padx=(0, 10), pady=(0, 2), sticky="w")

        ctk.CTkLabel(
            bar,
            text=status_display,
            font=("Segoe UI", 11),
            text_color="#2ECC71" if status == "completed" else "#8899AA",
        ).grid(row=2, column=1, padx=(0, 10), pady=(0, 10), sticky="w")

        self.back_btn = ctk.CTkButton(
            bar,
            text="\u2190 Volver",
            command=self._on_back,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=100,
            height=36,
            font=("Segoe UI", 13),
        )
        self.back_btn.grid(row=0, column=4, rowspan=3, padx=(4, 16), pady=10)

    def _create_items_table(self):
        table_frame = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        table_frame.grid(row=2, column=0, padx=20, pady=(4, 8), sticky="nsew")
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(table_frame, fg_color="#333333", corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        for col_idx, (label, weight) in enumerate(RESULT_COLUMNS):
            header.grid_columnconfigure(col_idx, weight=weight)
            ctk.CTkLabel(
                header,
                text=label,
                font=("Segoe UI", 11, "bold"),
                text_color="#ffffff",
                fg_color="#333333",
                padx=6,
                pady=8,
            ).grid(row=0, column=col_idx, padx=(6, 2), pady=8, sticky="w")

        self.rows_container = ctk.CTkScrollableFrame(
            table_frame, fg_color="transparent", corner_radius=0
        )
        self.rows_container.grid(row=1, column=0, sticky="nsew", pady=(1, 0))
        for col_idx, (_, weight) in enumerate(RESULT_COLUMNS):
            self.rows_container.grid_columnconfigure(col_idx, weight=weight)

        items = self.quote.get("items", [])
        if not items:
            self._show_empty_state()
            return

        for idx, item in enumerate(items):
            self._create_item_row(idx, item)

    def _create_item_row(self, idx: int, item: dict):
        bg = "#1e1e1e" if idx % 2 == 0 else "#252525"
        row_frame = ctk.CTkFrame(
            self.rows_container, fg_color=bg, corner_radius=0, height=34
        )
        row_frame.grid(
            row=idx,
            column=0,
            columnspan=len(RESULT_COLUMNS),
            sticky="ew",
            pady=0,
        )
        for col_idx, (_, weight) in enumerate(RESULT_COLUMNS):
            row_frame.grid_columnconfigure(col_idx, weight=weight)

        prod_name = item.get("product_name") or item.get("normalized_name", "")
        qty = item.get("converted_qty") or item.get("requested_qty", 0)
        unit = item.get("requested_unit", "")
        solicitado_qty = item.get("requested_qty", 0)
        unit_price = item.get("unit_price", 0) or 0
        total_price = item.get("total_price", 0) or 0

        if isinstance(qty, (int, float)):
            qty_str = str(int(qty)) if qty == int(qty) else f"{qty:.2f}"
        else:
            qty_str = str(qty) if qty else ""

        solicitado = f"{solicitado_qty} {unit}" if unit else str(solicitado_qty)

        values = [
            str(idx + 1),
            prod_name,
            solicitado,
            qty_str,
            str(unit) if unit else "",
            f"S/ {unit_price:.2f}",
            f"S/ {total_price:.2f}",
        ]

        for col_idx, val in enumerate(values):
            ctk.CTkLabel(
                row_frame,
                text=val,
                font=("Segoe UI", 12),
                text_color="#ffffff",
                fg_color=bg,
                padx=6,
                pady=3,
                anchor="w",
                wraplength=200,
            ).grid(row=0, column=col_idx, padx=(6, 2), pady=3, sticky="w")

        self._row_widgets.append({"frame": row_frame})

    def _show_empty_state(self):
        frame = ctk.CTkFrame(
            self.rows_container,
            fg_color="#1e1e1e",
            corner_radius=0,
            height=120,
        )
        frame.grid(
            row=0,
            column=0,
            columnspan=len(RESULT_COLUMNS),
            sticky="ew",
            pady=0,
        )
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame,
            text="No hay items en esta cotizaci\u00f3n",
            font=("Segoe UI", 14),
            text_color="#8899AA",
        ).grid(row=0, column=0, padx=20, pady=40)

        self._row_widgets.append({"frame": frame})

    def _create_summary(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=3, column=0, padx=20, pady=(0, 4), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        total_items = self.quote.get("total_items", 0)
        subtotal = self.quote.get("subtotal", 0) or 0

        ctk.CTkLabel(
            bar,
            text=f"Items: {total_items}",
            font=("Segoe UI", 14, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=0, padx=(20, 8), pady=12, sticky="w")

        ctk.CTkLabel(
            bar,
            text=f"Subtotal: S/ {subtotal:,.2f}",
            font=("Segoe UI", 14, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=1, padx=(8, 20), pady=12, sticky="e")

    def _create_action_buttons(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=4, column=0, padx=20, pady=(0, 4), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        btn_frame = ctk.CTkFrame(bar, fg_color="transparent")
        btn_frame.grid(row=0, column=0, pady=10)

        self.export_btn = ctk.CTkButton(
            btn_frame,
            text="Exportar",
            command=self._on_export,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            height=38,
            font=("Segoe UI", 13),
        )
        self.export_btn.grid(row=0, column=0, padx=4)

        ctk.CTkButton(
            btn_frame,
            text="Volver a Cotizar",
            command=self._on_new_quote,
            fg_color="#1E4D7A",
            hover_color="#2A6BAA",
            height=38,
            font=("Segoe UI", 13),
        ).grid(row=0, column=1, padx=4)

        ctk.CTkButton(
            btn_frame,
            text="Volver",
            command=self._on_back,
            fg_color="#E74C3C",
            hover_color="#C0392B",
            height=38,
            font=("Segoe UI", 13),
            width=100,
        ).grid(row=0, column=2, padx=(20, 4))

    def _create_status_label(self):
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self.status_label.grid(row=5, column=0, pady=(0, 14))

    def _on_export(self):
        self._set_loading(True)
        threading.Thread(target=self._export_thread, daemon=True).start()

    def _export_thread(self):
        try:
            data = self.client.export_quote(self.quote_id)
            self.after(0, lambda d=data: self._save_file(d))
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al exportar: {msg}"
                ),
            )

    def _save_file(self, data: bytes):
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"cotizacion_{self.quote_id}.xlsx",
            initialdir=os.path.expanduser("~/Downloads"),
        )
        if filename:
            with open(filename, "wb") as f:
                f.write(data)
            self._show_success(f"Exportado a {filename}")
        self._set_loading(False)

    def _on_new_quote(self):
        self.app.show_quoting()

    def _on_back(self):
        self.app.show_quoting()

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self.export_btn.configure(state=state)
        self.back_btn.configure(state=state)

    def _show_success(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"\u2713 {msg}", text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"\u2717 {msg}", text_color="#E74C3C")

    @staticmethod
    def _format_date(date_str: str) -> str:
        try:
            parts = date_str.split("T")[0].split("-")
            if len(parts) == 3:
                return f"{parts[2]}-{parts[1]}-{parts[0]}"
        except Exception:
            pass
        return date_str[:10] if date_str else ""
