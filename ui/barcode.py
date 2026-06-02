from __future__ import annotations

import os
import threading
from tkinter import filedialog

import customtkinter as ctk

from ui.client import ApiClient

ACCENT = "#A0522D"
ACCENT_HOVER = "#C06A3E"

TABLE_COLUMNS = [
    ("#", 1),
    ("Archivo", 5),
    ("Items", 2),
    ("Match", 2),
    ("Revisar", 2),
    ("Estado", 2),
    ("Acci\u00f3n", 2),
]


class BarcodeFrame(ctk.CTkFrame):
    def __init__(self, parent: ctk.CTkFrame, client: ApiClient, app):
        super().__init__(parent)
        self.client = client
        self.app = app
        self.invoices: list[dict] = []
        self._row_widgets: list[dict] = []
        self._page = 0
        self._page_size = 25
        self._total = 0
        self._progress_bar: ctk.CTkProgressBar | None = None
        self._setup_ui()
        self._load_invoices()

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._create_header()
        self._create_upload_section()
        self._create_table_section()
        self._create_progress_bar()
        self._create_action_bar()
        self._create_pagination_bar()
        self._create_status_label()

    def _create_header(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=0, column=0, padx=20, pady=(20, 6), sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        accent = ctk.CTkFrame(bar, width=4, fg_color=ACCENT, corner_radius=0)
        accent.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(0, 10))

        ctk.CTkLabel(
            bar,
            text="C\u00d3DIGO DE BARRA",
            font=("Segoe UI", 17, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=1, padx=(0, 10), pady=(10, 2), sticky="w")

        ctk.CTkLabel(
            bar,
            text="Facturas PDF \u2192 c\u00f3digos de barra",
            font=("Segoe UI", 11),
            text_color="#8899AA",
        ).grid(row=1, column=1, padx=(0, 10), pady=(0, 10), sticky="w")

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
        self.back_btn.grid(row=0, column=4, rowspan=2, padx=(4, 16), pady=10)

    def _create_upload_section(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=1, column=0, padx=20, pady=(4, 6), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            bar,
            text="Cargar Factura",
            font=("Segoe UI", 14, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=0, padx=(16, 10), pady=12, sticky="w")

        self.upload_btn = ctk.CTkButton(
            bar,
            text="+ Cargar Factura",
            command=self._on_upload,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            height=36,
            font=("Segoe UI", 13, "bold"),
        )
        self.upload_btn.grid(row=0, column=1, padx=(4, 16), pady=10)

    def _create_table_section(self):
        self.table_container = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0
        )
        self.table_container.grid(
            row=2, column=0, padx=20, pady=(4, 4), sticky="nsew"
        )
        self.table_container.grid_columnconfigure(0, weight=1)

    def _create_action_bar(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=4, column=0, padx=20, pady=(4, 6), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        btn_frame = ctk.CTkFrame(bar, fg_color="transparent")
        btn_frame.grid(row=0, column=0, pady=10, padx=16, sticky="w")

        self.process_all_btn = ctk.CTkButton(
            btn_frame,
            text="\u25b6 Procesar Todos",
            command=self._on_process_all,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            height=36,
            font=("Segoe UI", 13, "bold"),
        )
        self.process_all_btn.grid(row=0, column=0, padx=(0, 8))

        self.export_all_btn = ctk.CTkButton(
            btn_frame,
            text="Exportar Todo",
            command=self._on_export_all,
            fg_color="#2ECC71",
            hover_color="#27AE60",
            height=36,
            font=("Segoe UI", 13, "bold"),
            state="disabled",
        )
        self.export_all_btn.grid(row=0, column=1, padx=(0, 8))

        self.clear_btn = ctk.CTkButton(
            btn_frame,
            text="Limpiar",
            command=self._on_clear,
            fg_color="#4D4D4D",
            hover_color="#666666",
            height=36,
            font=("Segoe UI", 13),
        )
        self.clear_btn.grid(row=0, column=2, padx=(0, 8))

    def _create_progress_bar(self):
        self._progress_bar = ctk.CTkProgressBar(
            self,
            orientation="horizontal",
            mode="indeterminate",
            fg_color="#333333",
            progress_color=ACCENT,
            height=4,
        )
        self._progress_bar.grid(row=3, column=0, padx=20, pady=(0, 0), sticky="ew")
        self._progress_bar.grid_remove()

    def _create_pagination_bar(self):
        self._pagination_bar = ctk.CTkFrame(
            self, corner_radius=14, fg_color="#2b2b2b"
        )
        self._pagination_bar.grid(row=5, column=0, padx=20, pady=(4, 6), sticky="ew")
        self._pagination_bar.grid_columnconfigure(1, weight=1)

        self._prev_btn = ctk.CTkButton(
            self._pagination_bar,
            text="\u25c0 Anterior",
            command=self._on_prev_page,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=100,
            height=32,
            font=("Segoe UI", 12),
        )
        self._prev_btn.grid(row=0, column=0, padx=(16, 4), pady=8)

        self._page_label = ctk.CTkLabel(
            self._pagination_bar,
            text="P\u00e1gina 1",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self._page_label.grid(row=0, column=1, padx=4, pady=8)

        self._next_btn = ctk.CTkButton(
            self._pagination_bar,
            text="Siguiente \u25b6",
            command=self._on_next_page,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=100,
            height=32,
            font=("Segoe UI", 12),
        )
        self._next_btn.grid(row=0, column=2, padx=(4, 16), pady=8)

    def _create_status_label(self):
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self.status_label.grid(row=6, column=0, pady=(0, 14))

    # ── Data Loading ─────────────────────────────────────────────────────

    def _load_invoices(self):
        self._set_loading(True)
        threading.Thread(target=self._fetch_invoices, daemon=True).start()

    def _fetch_invoices(self):
        try:
            skip = self._page * self._page_size
            result = self.client.get_invoices(skip=skip, limit=self._page_size)
            invoices = (
                result
                if isinstance(result, list)
                else result.get("items", [])
            )
            self._total = result.get("total", 0) if isinstance(result, dict) else len(invoices)
            self.after(0, lambda: self._render_invoices(invoices))
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al cargar: {msg}"
                ),
            )

    def _render_invoices(self, invoices: list[dict]):
        self._destroy_all_widgets()
        self._row_widgets.clear()

        self.invoices = invoices

        header = ctk.CTkFrame(
            self.table_container, fg_color="#333333", corner_radius=0
        )
        header.grid(row=0, column=0, sticky="ew")
        for col_idx, (label, weight) in enumerate(TABLE_COLUMNS):
            header.grid_columnconfigure(col_idx, weight=weight)
            ctk.CTkLabel(
                header,
                text=label,
                font=("Segoe UI", 11, "bold"),
                text_color="#ffffff",
                fg_color="#333333",
                padx=6,
                pady=6,
            ).grid(row=0, column=col_idx, padx=(6, 2), pady=6, sticky="w")

        if not invoices:
            self._show_empty_state()
            self._set_loading(False)
            return

        for idx, inv in enumerate(invoices):
            self._create_invoice_row(idx + 1, inv)

        self._update_pagination()
        self._update_export_buttons_state()
        self._set_loading(False)
        self.status_label.configure(
            text=f"\u2713 {len(invoices)} factura(s) cargadas",
            text_color="#4CAF50",
        )

    def _destroy_all_widgets(self):
        for row in self._row_widgets:
            for w in row.values():
                if isinstance(w, (ctk.CTkFrame, ctk.CTkButton, ctk.CTkLabel)):
                    w.destroy()

    def _create_invoice_row(self, idx: int, inv: dict):
        row_bg = "#1e1e1e" if idx % 2 == 0 else "#252525"

        row_frame = ctk.CTkFrame(
            self.table_container, fg_color=row_bg, corner_radius=0, height=34
        )
        row_frame.grid(row=idx + 1, column=0, sticky="ew", pady=0)
        for col_idx, (_, weight) in enumerate(TABLE_COLUMNS):
            row_frame.grid_columnconfigure(col_idx, weight=weight)

        inv_id = inv.get("id", "")
        status = inv.get("status", "pending")

        status_colors = {
            "pending": "#8899AA",
            "processing": "#D4AC0D",
            "completed": "#2ECC71",
            "error": "#E74C3C",
        }
        status_color = status_colors.get(status, "#8899AA")

        items_list = inv.get("items", []) or []
        items_count = len(items_list)
        match_count = sum(1 for it in items_list if it.get("matched_product_id"))
        review_count = sum(1 for it in items_list if it.get("needs_review"))

        values = [
            str(idx),
            inv.get("filename", "\u2014"),
            str(items_count),
            str(match_count),
            str(review_count),
            status.capitalize(),
        ]

        for col_idx, val in enumerate(values):
            ctk.CTkLabel(
                row_frame,
                text=val,
                font=("Segoe UI", 12),
                text_color=status_color if col_idx == 5 else "#ffffff",
                fg_color=row_bg,
                padx=6,
                pady=3,
                anchor="w",
                wraplength=200,
            ).grid(row=0, column=col_idx, padx=(6, 2), pady=3, sticky="w")

        action_frame = ctk.CTkFrame(row_frame, fg_color=row_bg, corner_radius=0)
        action_frame.grid(row=0, column=6, padx=(4, 8), pady=3, sticky="e")

        export_btn = None
        if status in ("pending", "error"):
            process_btn = ctk.CTkButton(
                action_frame,
                text="Procesar",
                fg_color=ACCENT,
                hover_color=ACCENT_HOVER,
                width=70,
                height=26,
                font=("Segoe UI", 10),
                command=lambda i_id=inv_id: self._on_process_invoice(i_id),
            )
            process_btn.grid(row=0, column=0, padx=(0, 4))
        else:
            export_btn = ctk.CTkButton(
                action_frame,
                text="Exportar",
                fg_color="#2ECC71",
                hover_color="#27AE60",
                width=70,
                height=26,
                font=("Segoe UI", 10),
                command=lambda i_id=inv_id: self._on_export_invoice(i_id),
            )
            export_btn.grid(row=0, column=0, padx=(0, 4))
            if status != "processed":
                export_btn.configure(state="disabled")

        delete_btn = ctk.CTkButton(
            action_frame,
            text="Eliminar",
            fg_color="#B03A2E",
            hover_color="#7B241C",
            width=70,
            height=26,
            font=("Segoe UI", 10),
            command=lambda i_id=inv_id: self._on_delete_invoice(i_id),
        )
        delete_btn.grid(row=0, column=1, padx=(0, 0))

        self._row_widgets.append({
            "frame": row_frame,
            "export_btn": export_btn,
            "status": status,
        })

    def _show_empty_state(self):
        frame = ctk.CTkFrame(
            self.table_container,
            fg_color="#1e1e1e",
            corner_radius=10,
            height=100,
        )
        frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame,
            text="No hay facturas cargadas",
            font=("Segoe UI", 14),
            text_color="#8899AA",
        ).grid(row=0, column=0, padx=20, pady=35)

        self._row_widgets.append({"frame": frame})

    def _update_pagination(self):
        total_pages = max(1, (self._total + self._page_size - 1) // self._page_size)
        current_page = self._page + 1
        label = f"P\u00e1gina {current_page} de {total_pages} ({self._total} total)"
        self._page_label.configure(text=label)
        self._prev_btn.configure(state="normal" if self._page > 0 else "disabled")
        self._next_btn.configure(state="normal" if current_page < total_pages else "disabled")

    def _update_export_buttons_state(self):
        has_processed = any(
            inv.get("status") == "processed" for inv in self.invoices
        )
        self.export_all_btn.configure(state="normal" if has_processed else "disabled")

        for row in self._row_widgets:
            btn = row.get("export_btn")
            if btn:
                st = row.get("status", "")
                btn.configure(state="normal" if st == "processed" else "disabled")

    def _on_prev_page(self):
        if self._page > 0:
            self._page -= 1
            self._load_invoices()

    def _on_next_page(self):
        total_pages = max(1, (self._total + self._page_size - 1) // self._page_size)
        if self._page + 1 < total_pages:
            self._page += 1
            self._load_invoices()

    # ── Actions ──────────────────────────────────────────────────────────

    def _on_upload(self):
        filepath = filedialog.askopenfilename(
            title="Seleccionar Factura PDF",
            filetypes=[("PDF files", "*.pdf")],
        )
        if not filepath:
            return

        self._set_loading(True)
        threading.Thread(
            target=self._upload_thread, args=(filepath,), daemon=True
        ).start()

    def _upload_thread(self, filepath: str):
        try:
            self.client.upload_invoice(filepath)
            self.after(0, self._load_invoices)
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al cargar factura: {msg}"
                ),
            )

    def _on_process_invoice(self, invoice_id: str):
        self._set_loading(True)
        threading.Thread(
            target=self._process_invoice_thread,
            args=(invoice_id,),
            daemon=True,
        ).start()

    def _process_invoice_thread(self, invoice_id: str):
        try:
            self.client.process_invoice(invoice_id)
            self.after(0, self._load_invoices)
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al procesar: {msg}"
                ),
            )

    def _on_process_all(self):
        self._set_loading(True)
        threading.Thread(
            target=self._process_all_thread, daemon=True
        ).start()

    def _process_all_thread(self):
        try:
            result = self.client.process_all_invoices()
            processed = result.get("processed_count", 0)
            reviewed = result.get("reviewed_count", 0)
            self.after(
                0,
                lambda p=processed, r=reviewed: self._on_process_all_done(p, r),
            )
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al procesar todos: {msg}"
                ),
            )

    def _on_process_all_done(self, processed: int, reviewed: int):
        self._show_success(f"Procesados: {processed} items ({reviewed} para revisar)")
        self.export_all_btn.configure(state="normal" if processed > 0 else "disabled")
        self._load_invoices()

    def _on_export_invoice(self, invoice_id: str):
        self._set_loading(True)
        threading.Thread(
            target=self._export_invoice_thread,
            args=(invoice_id,),
            daemon=True,
        ).start()

    def _export_invoice_thread(self, invoice_id: str):
        try:
            data = self.client.export_invoice(invoice_id)
            self.after(0, lambda d=data: self._save_export_file(d))
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al exportar: {msg}"
                ),
            )

    def _on_export_all(self):
        self._set_loading(True)
        threading.Thread(
            target=self._export_all_thread, daemon=True
        ).start()

    def _export_all_thread(self):
        try:
            data = self.client.export_all_invoices()
            self.after(0, lambda d=data: self._save_export_file(d))
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al exportar todo: {msg}"
                ),
            )

    def _save_export_file(self, data: bytes):
        filename = filedialog.asksaveasfilename(
            title="Guardar archivo Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile="facturas_exportadas.xlsx",
            initialdir=os.path.expanduser("~/Downloads"),
        )
        if filename:
            with open(filename, "wb") as f:
                f.write(data)
            self._show_success(f"Exportado a {filename}")
            self._load_invoices()
        else:
            self._set_loading(False)

    def _on_delete_invoice(self, invoice_id: str):
        self._set_loading(True)
        threading.Thread(
            target=self._delete_invoice_thread,
            args=(invoice_id,),
            daemon=True,
        ).start()

    def _delete_invoice_thread(self, invoice_id: str):
        try:
            self.client.delete_invoice(invoice_id)
            self.after(0, self._load_invoices)
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al eliminar: {msg}"
                ),
            )

    def _on_clear(self):
        self._destroy_all_widgets()
        self._row_widgets.clear()
        self.invoices = []
        self.export_all_btn.configure(state="disabled")
        self.status_label.configure(text="", text_color="#8899AA")

    def _on_back(self):
        self.app.show_dashboard()

    # ── Loading / Status ────────────────────────────────────────────────

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self.upload_btn.configure(state=state)
        self.process_all_btn.configure(state=state)
        self.clear_btn.configure(state=state)
        self.back_btn.configure(state=state)
        self._prev_btn.configure(state=state)
        self._next_btn.configure(state=state)
        if loading:
            self.export_all_btn.configure(state="disabled")
        else:
            self._update_export_buttons_state()
        if loading:
            self._progress_bar.grid()
            self._progress_bar.start()
            self.status_label.configure(
                text="Procesando...", text_color="#8899AA"
            )
        else:
            self._progress_bar.stop()
            self._progress_bar.grid_remove()

    def _show_success(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"\u2713 {msg}", text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"\u2717 {msg}", text_color="#E74C3C")
