from __future__ import annotations

import threading
import tkinter.filedialog as fd
from datetime import date

import customtkinter as ctk

from ui.client import ApiClient
from ui.date_utils import dmy_to_ymd, today_dmy
from ui.payment_utils import PAYMENT_DISPLAY, map_payments_to_columns

ACCENT = "#1E4D7A"
ACCENT_HOVER = "#2A6BAA"

COLUMNS = [
    "Concepto",
    "Pago 1",
    "Pago 2",
    "Pago 3",
    "Total",
]

HEADER_PAD = {
    0: (30, 4),
    1: (4, 4),
    2: (4, 4),
    3: (4, 4),
    4: (4, 8),
}

HEADER_STICKY = {
    0: "w",
    1: "ew",
    2: "ew",
    3: "ew",
    4: "e",
}


class ReportFrame(ctk.CTkFrame):
    """Pantalla de reportes del módulo Caja Tienda."""

    def __init__(self, parent: ctk.CTkFrame, client: ApiClient, app):
        super().__init__(parent)
        self.client = client
        self.app = app
        self.report_data: list[dict] = []
        self._row_widgets: list[dict] = []
        self._setup_ui()

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._create_header()
        self._create_filters()
        self._create_table()
        self._create_totals()
        self._create_status_label()

    def _create_header(self):
        bar = ctk.CTkFrame(self, corner_radius=8, fg_color="#2b2b2b", height=38)
        bar.grid(row=0, column=0, padx=20, pady=(4, 2), sticky="ew")
        bar.grid_propagate(False)
        bar.grid_rowconfigure(0, weight=1)
        bar.grid_columnconfigure(2, weight=1)

        accent = ctk.CTkFrame(bar, width=4, fg_color=ACCENT, corner_radius=0)
        accent.grid(row=0, column=0, sticky="ns", padx=(0, 6))

        ctk.CTkLabel(
            bar,
            text="Caja Eximp Frereg",
            font=("Segoe UI", 17, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=1, padx=(0, 4), pady=8, sticky="w")

        ctk.CTkLabel(
            bar,
            text="Reportes de Movimientos",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        ).grid(row=0, column=2, padx=(0, 4), pady=8, sticky="w")

        self.back_btn = ctk.CTkButton(
            bar,
            text="← Movimientos",
            command=self._on_back,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=80,
            height=28,
            font=("Segoe UI", 12),
        )
        self.back_btn.grid(row=0, column=3, padx=(2, 8), pady=5)

    def _create_filters(self):
        filter_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="#2b2b2b")
        filter_frame.grid(row=1, column=0, padx=20, pady=(4, 6), sticky="ew")
        filter_frame.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(
            filter_frame,
            text="Generar Reporte",
            font=("Segoe UI", 15, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=0, columnspan=5, padx=16, pady=(10, 6), sticky="w")

        ctk.CTkLabel(
            filter_frame,
            text="Fecha inicio:",
            font=("Segoe UI", 12),
            text_color="#ffffff",
        ).grid(row=1, column=0, padx=(16, 4), pady=(2, 10), sticky="w")

        self.date_from_entry = ctk.CTkEntry(
            filter_frame,
            width=140,
            height=34,
            border_color="#444444",
            placeholder_text="DD-MM-YYYY",
            font=("Segoe UI", 13),
        )
        self.date_from_entry.grid(
            row=1, column=1, padx=(4, 8), pady=(2, 10), sticky="w"
        )
        today = date.today()
        first_day = today.replace(day=1)
        self.date_from_entry.insert(0, first_day.strftime("%d-%m-%Y"))

        ctk.CTkLabel(
            filter_frame,
            text="Fecha fin:",
            font=("Segoe UI", 12),
            text_color="#ffffff",
        ).grid(row=1, column=2, padx=(8, 4), pady=(2, 10), sticky="w")

        self.date_to_entry = ctk.CTkEntry(
            filter_frame,
            width=140,
            height=34,
            border_color="#444444",
            placeholder_text="DD-MM-YYYY",
            font=("Segoe UI", 13),
        )
        self.date_to_entry.grid(
            row=1, column=3, padx=(4, 8), pady=(2, 10), sticky="w"
        )
        self.date_to_entry.insert(0, today_dmy())

        self.generate_btn = ctk.CTkButton(
            filter_frame,
            text="Generar",
            command=self._on_generate,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            height=34,
            font=("Segoe UI", 13, "bold"),
            width=120,
        )
        self.generate_btn.grid(
            row=1, column=4, padx=(8, 16), pady=(2, 10), sticky="w"
        )

    def _create_table(self):
        table_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="#2b2b2b")
        table_frame.grid(row=3, column=0, padx=20, pady=(4, 6), sticky="nsew")
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(table_frame, fg_color="#333333", corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1, minsize=90)
        for c in (1, 2, 3, 4):
            header.grid_columnconfigure(c, weight=1, minsize=90)

        for col_idx, text in enumerate(COLUMNS):
            sticky = HEADER_STICKY[col_idx]
            h_pad = HEADER_PAD[col_idx]
            ctk.CTkLabel(
                header,
                text=text,
                font=("Segoe UI", 11, "bold"),
                text_color="#ffffff",
                fg_color="#333333",
                pady=5,
            ).grid(row=0, column=col_idx, padx=h_pad, pady=5, sticky=sticky)

        self.rows_container = ctk.CTkScrollableFrame(
            table_frame, fg_color="transparent", corner_radius=0
        )
        self.rows_container.grid(row=1, column=0, sticky="nsew", pady=(1, 0))
        for c in (0, 1, 2, 3, 4):
            self.rows_container.grid_columnconfigure(c, weight=1, minsize=90)

    def _create_totals(self):
        totals_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="#2b2b2b")
        totals_frame.grid(row=4, column=0, padx=20, pady=(0, 4), sticky="ew")
        totals_frame.grid_columnconfigure(1, weight=1)

        self.income_label = ctk.CTkLabel(
            totals_frame,
            text="Ingresos: S/ 0.00",
            font=("Segoe UI", 14, "bold"),
            text_color="#2ECC71",
        )
        self.income_label.grid(row=0, column=0, padx=(20, 12), pady=12, sticky="w")

        self.expense_label = ctk.CTkLabel(
            totals_frame,
            text="Egresos: S/ 0.00",
            font=("Segoe UI", 14, "bold"),
            text_color="#ff6666",
        )
        self.expense_label.grid(row=0, column=1, padx=12, pady=12, sticky="w")

        self.balance_label = ctk.CTkLabel(
            totals_frame,
            text="Balance: S/ 0.00",
            font=("Segoe UI", 14, "bold"),
            text_color="#ffffff",
        )
        self.balance_label.grid(row=0, column=2, padx=12, pady=12, sticky="w")

        self.export_btn = ctk.CTkButton(
            totals_frame,
            text="Exportar a PDF",
            command=self._on_export_pdf,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            height=34,
            font=("Segoe UI", 13),
            state="disabled",
        )
        self.export_btn.grid(row=0, column=3, padx=(12, 20), pady=10, sticky="e")

    def _create_status_label(self):
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self.status_label.grid(row=5, column=0, pady=(0, 14))

    def _on_generate(self):
        date_from = self.date_from_entry.get().strip()
        date_to = self.date_to_entry.get().strip()

        if not date_from or not date_to:
            self._show_error("Debe especificar fecha de inicio y fin.")
            return

        self._set_loading(True)
        threading.Thread(
            target=self._fetch_report,
            args=(dmy_to_ymd(date_from), dmy_to_ymd(date_to)),
            daemon=True,
        ).start()

    def _fetch_report(self, date_from: str, date_to: str):
        try:
            result = self.client.get_movement_report(date_from, date_to)
            items = result.get("items", result.get("data", []))
            self.after(0, lambda: self._render_report(items, result))
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al generar reporte: {msg}"
                ),
            )

    def _render_report(self, items: list[dict], result: dict):
        for row in self._row_widgets:
            for w in row.values():
                w.destroy()
        self._row_widgets.clear()

        self.report_data = items

        if not items:
            self._show_empty_state()
            self._update_totals(result)
            self._set_loading(False)
            return

        for idx, mov in enumerate(items):
            self._create_report_row(idx, mov)

        self._update_totals(result)
        self.export_btn.configure(state="normal")
        self.status_label.configure(
            text=f"✓ {len(items)} movimiento(s) encontrados",
            text_color="#4CAF50",
        )
        self._set_loading(False)

    def _create_report_row(self, idx: int, mov: dict):
        is_expense = mov.get("type") == "expense"
        bg = "#1e1e1e" if idx % 2 == 0 else "#252525"
        text_color = "#ff6666" if is_expense else "#ffffff"

        row_frame = ctk.CTkFrame(
            self.rows_container, fg_color=bg, corner_radius=0, height=36
        )
        row_frame.grid(
            row=idx, column=0, columnspan=len(COLUMNS), sticky="ew", pady=0
        )
        row_frame.grid_columnconfigure(0, weight=1, minsize=90)
        for c in (1, 2, 3, 4):
            row_frame.grid_columnconfigure(c, weight=1, minsize=90)

        # Concept
        ctk.CTkLabel(
            row_frame,
            text=mov.get("concept", ""),
            font=("Segoe UI", 12),
            text_color=text_color,
            fg_color=bg,
            padx=8,
            pady=3,
            anchor="w",
        ).grid(row=0, column=0, padx=(6, 4), pady=3, sticky="w")

        # Payment columns (col_map keys 2,3,4 → grid cols 1,2,3)
        payments = mov.get("payments", [])
        col_map = map_payments_to_columns(payments, is_expense)
        for grid_col, map_key in enumerate((2, 3, 4), start=1):
            p = col_map.get(map_key)
            if p:
                amt_val = p.get("amount", 0) or 0
                amt_text = f"S/ {amt_val:,.2f}" if not is_expense else f"-S/ {abs(amt_val):,.2f}"
                method = p.get("method", "")
                disp = PAYMENT_DISPLAY.get(method, method)
                cell = ctk.CTkFrame(row_frame, fg_color=bg, corner_radius=0)
                cell.grid(row=0, column=grid_col, padx=(4, 4), pady=4, sticky="ew")
                cell.grid_columnconfigure(0, weight=1)
                content = ctk.CTkFrame(cell, fg_color=bg, corner_radius=0)
                content.pack(expand=True)
                ctk.CTkLabel(
                    content,
                    text=amt_text,
                    font=("Segoe UI", 11, "bold"),
                    text_color=text_color,
                    fg_color=bg,
                ).pack(side="left", padx=(0, 4))
                ctk.CTkLabel(
                    content,
                    text=disp,
                    font=("Segoe UI", 11),
                    text_color="#AAAAAA",
                    fg_color=bg,
                ).pack(side="left")
            else:
                ctk.CTkLabel(
                    row_frame,
                    text="",
                    font=("Segoe UI", 11),
                    fg_color=bg,
                ).grid(row=0, column=grid_col, sticky="ns")

        # Total
        total = mov.get("total", 0) or 0
        total_str = f"S/ {total:,.2f}" if not is_expense else f"-S/ {abs(total):,.2f}"
        ctk.CTkLabel(
            row_frame,
            text=total_str,
            font=("Segoe UI", 12, "bold"),
            text_color=text_color,
            fg_color=bg,
            padx=6,
            pady=3,
            anchor="e",
        ).grid(row=0, column=4, padx=(4, 8), pady=3, sticky="e")

        self._row_widgets.append({"frame": row_frame})

    def _show_empty_state(self):
        row_frame = ctk.CTkFrame(
            self.rows_container, fg_color="#1e1e1e", corner_radius=0, height=100
        )
        row_frame.grid(
            row=0, column=0, columnspan=len(COLUMNS), sticky="ew", pady=0
        )
        row_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            row_frame,
            text="No se encontraron movimientos en el rango seleccionado.",
            font=("Segoe UI", 14),
            text_color="#8899AA",
        ).grid(row=0, column=0, padx=20, pady=35)
        self._row_widgets.append({"frame": row_frame})

    def _update_totals(self, result: dict):
        total_income = result.get("total_income", 0) or 0
        total_expense = result.get("total_expense", 0) or 0
        balance = result.get("balance", 0) or 0

        self.income_label.configure(text=f"Ingresos: S/ {total_income:,.2f}")
        self.expense_label.configure(text=f"Egresos: S/ {total_expense:,.2f}")
        self.balance_label.configure(
            text=f"Balance: S/ {balance:,.2f}",
            text_color="#2ECC71" if balance >= 0 else "#ff6666",
        )

    def _on_export_pdf(self):
        if not self.report_data:
            return

        date_from = self.date_from_entry.get().strip()
        date_to = self.date_to_entry.get().strip()

        import os
        default_name = f"planilla_{date_from}_a_{date_to}.pdf"
        default_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        filepath = fd.asksaveasfilename(
            defaultextension=".pdf",
            initialdir=default_dir,
            initialfile=default_name,
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            title="Guardar reporte PDF",
        )
        if not filepath:
            return

        self._set_loading(True)
        threading.Thread(
            target=self._export_pdf_thread,
            args=(dmy_to_ymd(date_from), dmy_to_ymd(date_to), filepath),
            daemon=True,
        ).start()

    def _export_pdf_thread(self, date_from: str, date_to: str, filepath: str):
        try:
            pdf_bytes = self.client.export_report_pdf(date_from, date_to)
            with open(filepath, "wb") as f:
                f.write(pdf_bytes)
            self.after(
                0,
                lambda fp=filepath: self._show_success(
                    f"PDF guardado: {fp}"
                ),
            )
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al exportar PDF: {msg}"
                ),
            )

    def _on_back(self):
        self.app.show_pos()

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self.generate_btn.configure(
            state=state, text="⏳ Generando…" if loading else "Generar"
        )
        self.back_btn.configure(state=state)
        if loading:
            self.status_label.configure(
                text="⏳ Generando reporte…", text_color="#8899AA"
            )

    def _show_success(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"✓ {msg}", text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"✗ {msg}", text_color="#E74C3C")
