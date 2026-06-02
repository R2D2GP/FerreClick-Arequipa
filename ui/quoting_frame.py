from __future__ import annotations

import threading

import customtkinter as ctk

from ui.client import ApiClient

ACCENT = "#1A6B4A"
ACCENT_HOVER = "#2A8A5C"

MODES = ["Notas por bolsa/bols\u00f3n IPS", "Notas de entrega Eximp Frereg"]
MODE_VALUES = {"Notas por bolsa/bols\u00f3n IPS": "ips", "Notas de entrega Eximp Frereg": "nota"}

TABLE_COLUMNS = [
    ("#", 1),
    ("Producto", 3),
    ("Solicitado", 1),
    ("Cantidad", 1),
    ("Match", 1),
    ("P. Unit.", 2),
    ("P. Total", 2),
]


class QuotingFrame(ctk.CTkFrame):
    def __init__(self, parent: ctk.CTkFrame, client: ApiClient, app):
        super().__init__(parent)
        self.client = client
        self.app = app
        self.current_result = None
        self._row_widgets: list[dict] = []
        self._processing = False
        self._setup_ui()
        self._set_mode_disabled()

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._create_header()
        self._create_mode_selector()
        self._create_input_section()
        self._create_results_section()
        self._create_summary_bar()
        self._create_action_buttons()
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
            text="NOTAS DE ENTREGA",
            font=("Segoe UI", 17, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=1, padx=(0, 4), pady=8, sticky="w")

        ctk.CTkLabel(
            bar,
            text="Cotizador IPS \u2014 Notas Eximp Frereg",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        ).grid(row=0, column=2, padx=(0, 4), pady=8, sticky="w")

        self.back_btn = ctk.CTkButton(
            bar,
            text="\u2190 Volver",
            command=self._on_back,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=80,
            height=28,
            font=("Segoe UI", 12),
        )
        self.back_btn.grid(row=0, column=4, padx=(2, 8), pady=5)

    def _create_mode_selector(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=1, column=0, padx=20, pady=(4, 6), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        self.mode_selector = ctk.CTkSegmentedButton(
            bar,
            values=MODES,
            selected_color=ACCENT,
            selected_hover_color=ACCENT_HOVER,
            font=("Segoe UI", 13),
            command=self._on_mode_select,
        )
        self.mode_selector.grid(row=0, column=0, padx=16, pady=10, sticky="ew")

    def _create_input_section(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=2, column=0, padx=20, pady=(4, 6), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        self.input_text = ctk.CTkTextbox(
            bar,
            height=120,
            font=("Segoe UI", 13),
            border_width=1,
            border_color="#444444",
        )
        self.input_text.grid(row=0, column=0, padx=16, pady=(10, 4), sticky="ew")
        self.input_text.insert("1.0", "Pegue aqu\u00ed la lista de productos...")
        self.input_text.bind("<FocusIn>", self._on_input_focus)

        btn_frame = ctk.CTkFrame(bar, fg_color="transparent")
        btn_frame.grid(row=1, column=0, pady=(4, 10))

        self.process_btn = ctk.CTkButton(
            btn_frame,
            text="Procesar",
            command=self._on_process,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            height=38,
            font=("Segoe UI", 13, "bold"),
            width=160,
        )
        self.process_btn.grid(row=0, column=0, padx=8)

        self.clear_btn = ctk.CTkButton(
            btn_frame,
            text="Limpiar",
            command=self._on_clear,
            fg_color="#4D4D4D",
            hover_color="#666666",
            height=38,
            font=("Segoe UI", 13),
            width=120,
        )
        self.clear_btn.grid(row=0, column=1, padx=8)

    def _create_results_section(self):
        self.results_container = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0
        )
        self.results_container.grid(
            row=3, column=0, padx=20, pady=(4, 8), sticky="nsew"
        )
        self.results_container.grid_columnconfigure(0, weight=1)

    def _create_summary_bar(self):
        self.summary_bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        self.summary_bar.grid(row=4, column=0, padx=20, pady=(0, 4), sticky="ew")
        self.summary_bar.grid_columnconfigure(3, weight=1)

        self.total_items_label = ctk.CTkLabel(
            self.summary_bar,
            text="Items: 0",
            font=("Segoe UI", 13, "bold"),
            text_color="#ffffff",
        )
        self.total_items_label.grid(row=0, column=0, padx=(16, 8), pady=10)

        self.matched_label = ctk.CTkLabel(
            self.summary_bar,
            text="Matched: 0",
            font=("Segoe UI", 13),
            text_color="#2ECC71",
        )
        self.matched_label.grid(row=0, column=1, padx=(8, 8), pady=10)

        self.unmatched_label = ctk.CTkLabel(
            self.summary_bar,
            text="Unmatched: 0",
            font=("Segoe UI", 13),
            text_color="#E74C3C",
        )
        self.unmatched_label.grid(row=0, column=2, padx=(8, 8), pady=10)

        self.subtotal_label = ctk.CTkLabel(
            self.summary_bar,
            text="Subtotal: S/ 0.00",
            font=("Segoe UI", 14, "bold"),
            text_color="#ffffff",
        )
        self.subtotal_label.grid(
            row=0, column=4, padx=(8, 16), pady=10, sticky="e"
        )

    def _create_action_buttons(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=5, column=0, padx=20, pady=(0, 4), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        btn_frame = ctk.CTkFrame(bar, fg_color="transparent")
        btn_frame.grid(row=0, column=0, pady=10)

        self.create_btn = ctk.CTkButton(
            btn_frame,
            text="Crear Cotizaci\u00f3n",
            command=self._on_create,
            fg_color="#2ECC71",
            hover_color="#27AE60",
            height=38,
            font=("Segoe UI", 13, "bold"),
            state="disabled",
        )
        self.create_btn.grid(row=0, column=0, padx=4)

        ctk.CTkButton(
            btn_frame,
            text="Volver",
            command=self._on_back,
            fg_color="#E74C3C",
            hover_color="#C0392B",
            height=38,
            font=("Segoe UI", 13),
            width=100,
        ).grid(row=0, column=3, padx=(20, 4))

    def _create_status_label(self):
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self.status_label.grid(row=6, column=0, pady=(0, 2))

        self.progress_bar = ctk.CTkProgressBar(
            self,
            mode="indeterminate",
            fg_color="#333333",
            progress_color=ACCENT,
            height=4,
            corner_radius=2,
        )
        self.progress_bar.grid(row=7, column=0, padx=80, pady=(0, 12), sticky="ew")
        self.progress_bar.grid_remove()

    def _set_mode_disabled(self):
        self.input_text.configure(state="disabled")
        self.process_btn.configure(state="disabled")
        self.clear_btn.configure(state="disabled")
        self.create_btn.configure(state="disabled")
        self.back_btn.configure(state="disabled")
        self.status_label.configure(
            text="Seleccione un modo de cotizaci\u00f3n arriba",
            text_color="#8899AA",
        )

    def _on_mode_select(self, value: str):
        self.input_text.configure(state="normal")
        self.process_btn.configure(state="normal")
        self.clear_btn.configure(state="normal")
        self.create_btn.configure(state="disabled")
        self.back_btn.configure(state="normal")
        self.status_label.configure(text="", text_color="#8899AA")
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", "Pegue aqu\u00ed la lista de productos...")

    def _on_input_focus(self, event=None):
        current = self.input_text.get("1.0", "end-1c").strip()
        if current == "Pegue aqu\u00ed la lista de productos...":
            self.input_text.delete("1.0", "end")

    def _on_process(self):
        if self._processing:
            return
        text = self.input_text.get("1.0", "end-1c").strip()
        if not text or text == "Pegue aqu\u00ed la lista de productos...":
            self._show_error("Ingrese texto para procesar")
            return

        mode = MODE_VALUES.get(self.mode_selector.get(), "ips")
        self._processing = True
        self._set_loading(True)
        self.status_label.configure(text="Procesando...", text_color="#8899AA")
        threading.Thread(
            target=self._process_thread, args=(text, mode), daemon=True
        ).start()

    def _process_thread(self, text: str, mode: str):
        try:
            if mode == "nota":
                result = self.client.process_nota_text(text)
            else:
                result = self.client.process_quote(text, mode)
            self.after(0, lambda: self._render_results(result))
        except Exception as e:
            detail = self._extract_error_detail(e)
            self.after(
                0,
                lambda msg=detail: self._show_error(f"Error al procesar: {msg}"),
            )
            self.after(0, lambda: setattr(self, "_processing", False))

    def _render_results(self, result: dict):
        self.current_result = result
        items = result.get("items", [])
        total_items = result.get("total_items", len(items))
        subtotal = result.get("subtotal", 0)
        matched_count = result.get("matched_count", 0)
        unmatched_count = result.get("unmatched_count", 0)

        for row in self._row_widgets:
            for w in row.values():
                w.destroy()
        self._row_widgets.clear()

        if not items:
            self._show_empty_results()
            self._set_loading(False)
            return

        header = ctk.CTkFrame(
            self.results_container, fg_color="#333333", corner_radius=0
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

        for idx, item in enumerate(items):
            self._create_result_row(idx + 1, item)

        self.total_items_label.configure(text=f"Items: {total_items}")
        self.matched_label.configure(text=f"Matched: {matched_count}")
        self.unmatched_label.configure(text=f"Unmatched: {unmatched_count}")
        self.subtotal_label.configure(text=f"Subtotal: S/ {subtotal:,.2f}")

        self.create_btn.configure(state="normal")
        self._processing = False
        self._set_loading(False)
        self._show_success(f"{total_items} item(s) procesados")

    def _create_result_row(self, idx: int, item: dict):
        matched = item.get("matched", False)
        row_bg = "#1e1e1e" if idx % 2 == 0 else "#252525"

        row_frame = ctk.CTkFrame(
            self.results_container, fg_color=row_bg, corner_radius=0, height=34
        )
        row_frame.grid(row=idx + 1, column=0, sticky="ew", pady=0)
        for col_idx, (_, weight) in enumerate(TABLE_COLUMNS):
            row_frame.grid_columnconfigure(col_idx, weight=weight)

        producto = item.get("producto_exacto") or item.get("producto", "")
        cantidad = item.get("converted_qty") or item.get("cantidad", 0)
        unidad = item.get("unidad", "")
        solicitado_qty = item.get("cantidad", 0)
        precio = float(item["precio"]) if item.get("precio") else 0
        total_price = float(item["total_price"]) if item.get("total_price") else 0

        if isinstance(cantidad, (int, float)):
            cantidad_str = str(int(cantidad)) if cantidad == int(cantidad) else f"{cantidad:.2f}"
        else:
            cantidad_str = str(cantidad) if cantidad else ""

        solicitado = f"{solicitado_qty} {unidad}" if unidad else str(solicitado_qty)

        match_str = "\u2713" if matched else "\u2717"
        match_color = "#2ECC71" if matched else "#E74C3C"

        values = [
            str(idx),
            producto,
            solicitado,
            cantidad_str,
            match_str,
            f"S/ {precio:.2f}" if precio else "\u2014",
            f"S/ {total_price:.2f}" if total_price else "\u2014",
        ]

        for col_idx, val in enumerate(values):
            ctk.CTkLabel(
                row_frame,
                text=val,
                font=("Segoe UI", 12),
                text_color=match_color if col_idx == 4 else "#ffffff",
                fg_color=row_bg,
                padx=6,
                pady=3,
                anchor="w",
                wraplength=200,
            ).grid(row=0, column=col_idx, padx=(6, 2), pady=3, sticky="w")

        self._row_widgets.append({"frame": row_frame})

    def _show_empty_results(self):
        frame = ctk.CTkFrame(
            self.results_container,
            fg_color="#1e1e1e",
            corner_radius=10,
            height=120,
        )
        frame.grid(row=0, column=0, sticky="ew", pady=(10, 0))
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame,
            text="No se encontraron productos",
            font=("Segoe UI", 14),
            text_color="#8899AA",
        ).grid(row=0, column=0, padx=20, pady=40)

        self._row_widgets.append({"frame": frame})

    def _on_create(self):
        if self._processing or not self.current_result:
            return
        text = self.input_text.get("1.0", "end-1c").strip()
        mode = MODE_VALUES.get(self.mode_selector.get(), "ips")
        items = self.current_result.get("items", [])
        client_id = self.current_result.get("client_id")
        metadata_json = self.current_result.get("metadata_json")
        self._processing = True
        self._set_loading(True)
        threading.Thread(
            target=self._create_thread,
            args=(text, mode, items, client_id, metadata_json),
            daemon=True,
        ).start()

    def _create_thread(self, text: str, mode: str, items: list[dict], client_id: str | None = None, metadata_json: str | None = None):
        try:
            quote = self.client.create_quote_from_process(
                text=text,
                mode=mode,
                items=items,
                client_id=client_id,
                metadata_json=metadata_json,
            )
            self.after(0, lambda q=quote: self._on_created(q))
        except Exception as e:
            detail = self._extract_error_detail(e)
            self.after(
                0,
                lambda msg=detail: self._show_error(
                    f"Error al crear cotizaci\u00f3n: {msg}"
                ),
            )
            self.after(0, lambda: setattr(self, "_processing", False))

    def _on_created(self, quote: dict):
        self._processing = False
        self._show_success(
            f"Cotizaci\u00f3n #{quote.get('id', '')} creada"
        )
        self.app.show_quoting_result(quote)

    def _on_clear(self):
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", "Pegue aqu\u00ed la lista de productos...")
        for row in self._row_widgets:
            for w in row.values():
                w.destroy()
        self._row_widgets.clear()
        self.current_result = None
        self.total_items_label.configure(text="Items: 0")
        self.matched_label.configure(text="Matched: 0")
        self.unmatched_label.configure(text="Unmatched: 0")
        self.subtotal_label.configure(text="Subtotal: S/ 0.00")
        self.create_btn.configure(state="disabled")
        self.status_label.configure(text="", text_color="#8899AA")

    def _on_back(self):
        self.app.show_dashboard()

    @staticmethod
    def _extract_error_detail(e: Exception) -> str:
        msg = str(e)
        try:
            resp = getattr(e, "response", None)
            if resp is not None:
                body = resp.json()
                detail = body.get("detail", msg)
                if isinstance(detail, list):
                    detail = "; ".join(
                        d.get("msg", str(d)) for d in detail
                    )
                return detail
        except Exception:
            pass
        return msg

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self.process_btn.configure(state=state)
        self.clear_btn.configure(state=state)
        self.create_btn.configure(state=state)
        self.back_btn.configure(state=state)
        if loading:
            self.progress_bar.grid()
            self.progress_bar.start()
            self.status_label.configure(
                text="Procesando...", text_color="#8899AA"
            )
        else:
            self.progress_bar.stop()
            self.progress_bar.grid_remove()

    def _show_success(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"\u2713 {msg}", text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"\u2717 {msg}", text_color="#E74C3C")
