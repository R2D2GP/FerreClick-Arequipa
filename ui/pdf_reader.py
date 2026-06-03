from __future__ import annotations

import os
import re
import threading
from tkinter import filedialog

import customtkinter as ctk
import httpx

from ui.client import ApiClient

ACCENT = "#6B5A1A"
ACCENT_HOVER = "#8A7030"

TABLE_COLUMNS = [
    ("#", 1),
    ("Archivo", 5),
    ("Vendedor", 3),
    ("Cliente", 3),
    ("Total", 2),
    ("Estado", 2),
    ("Acci\u00f3n", 2),
]

LOG_COLORS = {
    "success": "#2ECC71",
    "warning": "#D4AC0D",
    "error": "#E74C3C",
    "info": "#8899AA",
}


class PDFReaderFrame(ctk.CTkFrame):
    def __init__(self, parent: ctk.CTkFrame, client: ApiClient, app):
        super().__init__(parent)
        self.client = client
        self.app = app
        self.docs: list[dict] = []
        self._row_widgets: list[dict] = []
        self._log_widgets: list[ctk.CTkFrame] = []
        self._export_enabled = False
        self._progress_bar: ctk.CTkProgressBar | None = None
        self._setup_ui()
        self.app.protocol("WM_DELETE_WINDOW", self._on_close_window)

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._create_header()
        self._create_upload_section()
        self._create_progress_bar()
        self._create_table_section()
        self._create_action_bar()
        self._create_log_section()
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
            text="LECTOR PDFs",
            font=("Segoe UI", 17, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=1, padx=(0, 4), pady=8, sticky="w")

        ctk.CTkLabel(
            bar,
            text="Extraer datos de notas PDF",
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

    def _create_upload_section(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=1, column=0, padx=20, pady=(4, 6), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            bar,
            text="Cargar PDF",
            font=("Segoe UI", 14, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=0, padx=(16, 10), pady=12, sticky="w")

        self.upload_btn = ctk.CTkButton(
            bar,
            text="+ Cargar PDF",
            command=self._on_upload,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            height=36,
            font=("Segoe UI", 13, "bold"),
        )
        self.upload_btn.grid(row=0, column=1, padx=(4, 16), pady=10)

    def _create_progress_bar(self):
        self._progress_frame = ctk.CTkFrame(self, fg_color="transparent", height=4)
        self._progress_frame.grid(row=2, column=0, padx=20, pady=(0, 2), sticky="ew")
        self._progress_frame.grid_columnconfigure(0, weight=1)
        self._progress_bar = ctk.CTkProgressBar(
            self._progress_frame, mode="determinate", height=4
        )
        self._progress_bar.grid(row=0, column=0, sticky="ew")
        self._progress_bar.set(0)
        self._progress_bar.grid_remove()

    def _show_progress_determinate(self, value: float):
        if self._progress_bar is None:
            return
        self._progress_bar.configure(mode="determinate")
        self._progress_bar.grid()
        self._progress_bar.set(value)
        self.update_idletasks()

    def _show_progress_indeterminate(self):
        if self._progress_bar is None:
            return
        self._progress_bar.configure(mode="indeterminate")
        self._progress_bar.grid()
        try:
            self._progress_bar.start()
        except Exception:
            pass
        self.update_idletasks()

    def _hide_progress(self):
        if self._progress_bar is None:
            return
        self._progress_bar.stop()
        self._progress_bar.grid_remove()

    def _create_table_section(self):
        self.table_container = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0
        )
        self.table_container.grid(
            row=3, column=0, padx=20, pady=(4, 4), sticky="nsew"
        )
        self.table_container.grid_columnconfigure(0, weight=1)

    def _create_action_bar(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=4, column=0, padx=20, pady=(4, 6), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        btn_frame = ctk.CTkFrame(bar, fg_color="transparent")
        btn_frame.grid(row=0, column=0, pady=10, padx=16, sticky="ew")
        for i in range(4):
            btn_frame.grid_columnconfigure(i, weight=0)

        self.process_all_btn = ctk.CTkButton(
            btn_frame,
            text="\u25b6 Procesar Todo",
            command=self._on_process_all,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            height=32,
            font=("Segoe UI", 12, "bold"),
        )
        self.process_all_btn.grid(row=0, column=0, padx=(0, 6))

        self.export_btn = ctk.CTkButton(
            btn_frame,
            text="Exportar Excel",
            command=self._on_export,
            fg_color="#2ECC71",
            hover_color="#27AE60",
            height=32,
            font=("Segoe UI", 12, "bold"),
            state="disabled",
        )
        self.export_btn.grid(row=0, column=1, padx=(0, 6))

        self.clear_btn = ctk.CTkButton(
            btn_frame,
            text="Limpiar",
            command=self._on_clear,
            fg_color="#4D4D4D",
            hover_color="#666666",
            height=32,
            font=("Segoe UI", 12),
        )
        self.clear_btn.grid(row=0, column=2, padx=(0, 6))

        self.vendor_btn = ctk.CTkButton(
            btn_frame,
            text="Vendedores",
            command=self._on_vendors,
            fg_color="#A0522D",
            hover_color="#C06030",
            height=32,
            font=("Segoe UI", 12),
        )
        self.vendor_btn.grid(row=0, column=3, padx=(0, 6))

    def _create_log_section(self):
        self.log_container = ctk.CTkScrollableFrame(
            self, fg_color="#2b2b2b", corner_radius=14, height=120
        )
        self.log_container.grid(
            row=5, column=0, padx=20, pady=(4, 4), sticky="ew"
        )
        self.log_container.grid_columnconfigure(0, weight=1)

        self._add_log_entry("Sistema", "Listo para procesar documentos", "info")

    def _create_status_label(self):
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self.status_label.grid(row=6, column=0, pady=(0, 14))

    # ── Log ──────────────────────────────────────────────────────────────

    def _add_log_entry(self, source: str, message: str, level: str = "info"):
        color = LOG_COLORS.get(level, "#8899AA")

        entry_frame = ctk.CTkFrame(
            self.log_container, fg_color="#1e1e1e", corner_radius=6
        )
        entry_frame.grid(
            row=len(self._log_widgets), column=0, sticky="ew", pady=(2, 2), padx=4
        )
        entry_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            entry_frame,
            text=message,
            font=("Segoe UI", 11),
            text_color=color,
            fg_color="#1e1e1e",
            anchor="w",
            padx=10,
            pady=4,
        ).grid(row=0, column=0, sticky="w")

        self._log_widgets.append(entry_frame)
        self.after(50, self._scroll_log_to_bottom)

    def _scroll_log_to_bottom(self):
        try:
            self.log_container._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    # ── Data Loading ─────────────────────────────────────────────────────

    def _load_docs(self):
        self._set_loading(True)
        threading.Thread(target=self._fetch_docs, daemon=True).start()

    def _fetch_docs(self):
        try:
            result = self.client.get_docs()
            docs = result if isinstance(result, list) else result.get("items", [])
            missing = result.get("missing", []) if isinstance(result, dict) else []
            self.after(0, lambda: self._render_docs(docs, missing))
        except httpx.ConnectError:
            self.after(0, lambda: self._show_error(
                "No se pudo conectar al servicio Lector PDFs (puerto 8005). "
                "¿Ejecutaste run_docs_reader.bat?"
            ))
        except httpx.TimeoutException:
            self.after(0, lambda: self._show_error(
                "El servicio Lector PDFs no respondió a tiempo (timeout). "
                "Revisa que esté corriendo en el puerto 8005."
            ))
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(f"Error al cargar: {msg}"),
            )

    def _render_docs(self, docs: list[dict], missing: list[str] | None = None):
        for row in self._row_widgets:
            for w in row.values():
                w.destroy()
        self._row_widgets.clear()

        self.docs = docs
        missing = missing or []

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

        if not docs and not missing:
            self._show_empty_state()
            self._set_loading(False)
            return

        # Merge missing notes into the display in sorted order by (number, full_string)
        def _merge_key(s: str) -> tuple:
            m = re.match(r"(\d+)", s)
            return (int(m.group(1)), s) if m else (10**12, s)

        m_iter = iter(sorted(missing, key=_merge_key))
        next_m = next(m_iter, None)
        all_rows: list[dict | int | str] = []
        for doc in docs:
            raw = doc.get("note_number") or ""
            while next_m is not None and _merge_key(next_m) < _merge_key(raw):
                all_rows.append(next_m)
                next_m = next(m_iter, None)
            all_rows.append(doc)
        while next_m is not None:
            all_rows.append(next_m)
            next_m = next(m_iter, None)

        row_num = 0
        for entry in all_rows:
            row_num += 1
            if not isinstance(entry, dict):
                self._create_missing_row(row_num, str(entry))
            else:
                self._create_doc_row(row_num, entry)

        if missing:
            self._add_log_entry(
                "Sistema",
                f"Notas faltantes: {', '.join(str(m) for m in missing)}",
                "warning",
            )

        self._set_loading(False)
        total_str = f"{len(docs)} documento(s)"
        if missing:
            total_str += f" — {len(missing)} nota(s) faltante(s)"
        self.status_label.configure(
            text=f"\u2713 {total_str}",
            text_color="#4CAF50" if not missing else "#D4AC0D",
        )

    def _create_doc_row(self, idx: int, doc: dict):
        row_bg = "#1e1e1e" if idx % 2 == 0 else "#252525"

        row_frame = ctk.CTkFrame(
            self.table_container, fg_color=row_bg, corner_radius=0, height=34
        )
        row_frame.grid(row=idx + 1, column=0, sticky="ew", pady=0)
        for col_idx, (_, weight) in enumerate(TABLE_COLUMNS):
            row_frame.grid_columnconfigure(col_idx, weight=weight)

        doc_id = doc.get("id", "")
        status = doc.get("status", "pending")

        status_colors = {
            "pending": "#8899AA",
            "processed": "#2ECC71",
            "duplicate": "#D4AC0D",
            "error": "#E74C3C",
        }
        status_color = status_colors.get(status, "#8899AA")

        total = doc.get("total", 0) or 0
        total_str = f"S/ {total:,.2f}" if total else "\u2014"

        values = [
            str(idx),
            doc.get("original_filename") or doc.get("filename", "\u2014"),
            doc.get("vendor", "\u2014"),
            doc.get("client_name", "\u2014"),
            total_str,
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

        delete_btn = ctk.CTkButton(
            row_frame,
            text="Eliminar",
            fg_color="#B03A2E",
            hover_color="#7B241C",
            width=70,
            height=26,
            font=("Segoe UI", 10),
            command=lambda d_id=doc_id: self._on_delete_doc(d_id),
        )
        delete_btn.grid(row=0, column=6, padx=(4, 8), pady=3, sticky="e")

        self._row_widgets.append({"frame": row_frame, "delete_btn": delete_btn})

    def _create_missing_row(self, idx: int, note_number: str):
        row_bg = "#3d2020"
        row_frame = ctk.CTkFrame(
            self.table_container, fg_color=row_bg, corner_radius=0, height=34
        )
        row_frame.grid(row=idx + 1, column=0, sticky="ew", pady=0)
        for col_idx, (_, weight) in enumerate(TABLE_COLUMNS):
            row_frame.grid_columnconfigure(col_idx, weight=weight)

        values = [
            str(idx),
            f"NOTA FALTANTE — {note_number}",
            "\u2014",
            "\u2014",
            "\u2014",
            "Faltante",
        ]
        for col_idx, val in enumerate(values):
            ctk.CTkLabel(
                row_frame,
                text=val,
                font=("Segoe UI", 12),
                text_color="#FF6B6B",
                fg_color=row_bg,
                padx=6,
                pady=3,
                anchor="w",
                wraplength=200,
            ).grid(row=0, column=col_idx, padx=(6, 2), pady=3, sticky="w")

        self._row_widgets.append({"frame": row_frame})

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
            text="No hay documentos cargados",
            font=("Segoe UI", 14),
            text_color="#8899AA",
        ).grid(row=0, column=0, padx=20, pady=35)

        self._row_widgets.append({"frame": frame})

    # ── Actions ──────────────────────────────────────────────────────────

    def _on_upload(self):
        filepaths = filedialog.askopenfilenames(
            title="Seleccionar PDFs",
            filetypes=[("PDF files", "*.pdf")],
        )
        if not filepaths:
            return

        self._set_loading(True)
        for fp in filepaths:
            fname = os.path.basename(fp)
            self._add_log_entry("Usuario", f"Cargando {fname}...", "info")
        threading.Thread(
            target=self._upload_thread, args=(filepaths,), daemon=True
        ).start()

    def _upload_thread(self, filepaths: tuple):
        total = len(filepaths)
        self.after(0, lambda: self._show_progress_determinate(0))
        for i, filepath in enumerate(filepaths):
            try:
                result = self.client.upload_doc(filepath)
                filename = result.get("filename", os.path.basename(filepath))
                self.after(
                    0,
                    lambda f=filename: self._add_log_entry(
                        "Upload", f"Documento cargado: {f}", "success"
                    ),
                )
            except Exception as exc:
                emsg = str(exc)
                self.after(
                    0,
                    lambda msg=emsg: self._add_log_entry(
                        "Upload", f"Error al cargar: {msg}", "error"
                    ),
                )
                self.after(
                    0, lambda msg=emsg: self._show_error(f"Error al cargar: {msg}")
                )
            self.after(0, lambda v=(i + 1) / total: self._show_progress_determinate(v))
        self.after(0, self._hide_progress)
        self.after(0, self._load_docs)
        self.after(0, lambda: self._set_loading(False))

    def _on_process_all(self):
        self._set_loading(True)
        self._add_log_entry("Sistema", "Procesando todos los documentos...", "info")
        threading.Thread(target=self._process_all_thread, daemon=True).start()

    def _process_all_thread(self):
        self.after(0, self._show_progress_indeterminate)
        try:
            result = self.client.process_docs()
            processed = result.get("processed_count", 0)
            errors = result.get("duplicate_count", 0)
            msg = f"Procesados: {processed}, Duplicados: {errors}"
            self.after(0, self._hide_progress)
            self.after(
                0,
                lambda m=msg, p=processed, e=errors: self._on_process_done(
                    m, p, e
                ),
            )
        except Exception as exc:
            self.after(0, self._hide_progress)
            emsg = str(exc)
            self.after(
                0,
                lambda msg=emsg: self._add_log_entry(
                    "Sistema", f"Error al procesar: {msg}", "error"
                ),
            )
            self.after(0, lambda msg=emsg: self._show_error(f"Error al procesar: {msg}"))

    def _on_process_done(self, msg: str, processed: int, errors: int):
        level = "success" if errors == 0 else "warning"
        self._add_log_entry("Sistema", msg, level)
        if errors == 0:
            self._show_success(f"Documentos procesados: {processed}")
        else:
            self._show_error(f"Procesados: {processed}, Errores: {errors}")
        self._export_enabled = True
        self.export_btn.configure(state="normal")
        self._load_docs()

    def _on_export(self):
        self._set_loading(True)
        self._add_log_entry("Sistema", "Exportando a Excel...", "info")
        threading.Thread(target=self._export_thread, daemon=True).start()

    def _export_thread(self):
        self.after(0, self._show_progress_indeterminate)
        try:
            data = self.client.export_docs()
            self.after(0, lambda d=data: self._save_export_file(d))
        except Exception as exc:
            self.after(0, self._hide_progress)
            emsg = str(exc)
            self.after(
                0,
                lambda msg=emsg: self._add_log_entry(
                    "Sistema", f"Error al exportar: {msg}", "error"
                ),
            )
            self.after(0, lambda msg=emsg: self._show_error(f"Error al exportar: {msg}"))

    def _save_export_file(self, data: bytes):
        self._hide_progress()
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile="documentos_exportados.xlsx",
            initialdir=os.path.expanduser("~/Downloads"),
        )
        if filename:
            with open(filename, "wb") as f:
                f.write(data)
            self._add_log_entry("Sistema", f"Exportado a {filename}", "success")

            try:
                result = self.client.clear_all_docs()
                msg = result.get("message", "Documentos eliminados")
            except Exception as e:
                msg = f"Auto-limpieza falló: {e}"

            for row in self._row_widgets:
                for w in row.values():
                    w.destroy()
            self._row_widgets.clear()
            self.docs = []

            self._add_log_entry("Sistema", msg, "info")
            self.status_label.configure(text="", text_color="#8899AA")
        self._set_loading(False)

    def _on_delete_doc(self, doc_id: str):
        self._set_loading(True)
        threading.Thread(
            target=self._delete_doc_thread, args=(doc_id,), daemon=True
        ).start()

    def _delete_doc_thread(self, doc_id: str):
        try:
            self.client.delete_doc(doc_id)
            self.after(
                0,
                lambda: self._add_log_entry(
                    "Sistema", f"Documento {doc_id} eliminado", "warning"
                ),
            )
            self.after(0, self._load_docs)
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(
                    f"Error al eliminar: {msg}"
                ),
            )

    def _on_clear(self):
        self._hide_progress()
        try:
            result = self.client.clear_all_docs()
            msg = result.get("message", "Documentos eliminados")
            log_type = "success"
        except Exception as e:
            msg = f"No se pudieron eliminar del servidor: {e}"
            log_type = "error"

        for row in self._row_widgets:
            for w in row.values():
                w.destroy()
        self._row_widgets.clear()
        self.docs = []

        for log_entry in self._log_widgets:
            log_entry.destroy()
        self._log_widgets.clear()

        self._add_log_entry("Sistema", msg, log_type)
        self.status_label.configure(text="", text_color="#8899AA")
        self._export_enabled = False
        self.export_btn.configure(state="disabled")

    def _on_back(self):
        if self.docs:
            self._show_cleanup_warning()
            return
        self._do_back()

    def _on_close_window(self):
        if self.docs:
            self._show_cleanup_warning()
            return
        self._do_close()

    def _do_back(self):
        self.app.protocol("WM_DELETE_WINDOW", self.app.destroy)
        self.app.show_dashboard()

    def _do_close(self):
        self.app.protocol("WM_DELETE_WINDOW", self.app.destroy)
        self.app.destroy()

    def _show_cleanup_warning(self):
        win = ctk.CTkToplevel(self)
        win.title("Aviso")
        win.geometry("380x150")
        win.resizable(False, False)
        win.grab_set()
        win.transient(self)
        win.configure(fg_color="#1A1D23")

        ctk.CTkLabel(
            win,
            text="Primero debes limpiar los archivos antes de salir.",
            font=("Segoe UI", 13),
            text_color="#ffffff",
            wraplength=340,
        ).pack(fill="x", padx=20, pady=(20, 16))

        ctk.CTkButton(
            win,
            text="Entendido",
            command=win.destroy,
            fg_color="#4D4D4D",
            hover_color="#666666",
            height=30,
            font=("Segoe UI", 12),
        ).pack(padx=20)

    # ── Loading / Status ────────────────────────────────────────────────

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self.upload_btn.configure(state=state)
        self.process_all_btn.configure(state=state)
        self.clear_btn.configure(state=state)
        self.vendor_btn.configure(state=state)
        self.back_btn.configure(state=state)
        if loading:
            self.export_btn.configure(state="disabled")
        else:
            self.export_btn.configure(state="normal" if self._export_enabled else "disabled")
        if loading:
            self.status_label.configure(
                text="Procesando...", text_color="#8899AA"
            )

    def _show_success(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"\u2713 {msg}", text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"\u2717 {msg}", text_color="#E74C3C")

    def _on_vendors(self):
        VendorManager(self.client)


class VendorManager(ctk.CTkToplevel):
    def __init__(self, client: ApiClient):
        super().__init__()
        self.client = client
        self.title("Ferre Click — Configurar Vendedores")
        self.geometry("600x450")
        self.resizable(False, False)
        self.grab_set()
        self.transient(self.master)
        self.configure(fg_color="#1A1D23")

        self._setup_ui()
        self._load_vendors()

    def _setup_ui(self):
        desc = ctk.CTkLabel(
            self,
            text="Gestiona el mapeo de códigos de vendedor extraídos de los PDFs.",
            font=("Segoe UI", 12),
            text_color="#8899AA",
            wraplength=560,
            justify="left",
        )
        desc.pack(fill="x", padx=20, pady=(16, 4))

        info = ctk.CTkLabel(
            self,
            text="El código numérico (1,2,3,4) se lee del PDF en 'Código vendedor: N'. "
                  "Cambia el nombre cuando un vendedor reemplaza a otro.",
            font=("Segoe UI", 10),
            text_color="#667788",
            wraplength=560,
            justify="left",
        )
        info.pack(fill="x", padx=20, pady=(0, 12))

        # Table
        self.table = ctk.CTkScrollableFrame(
            self, fg_color="#2b2b2b", corner_radius=8
        )
        self.table.pack(fill="both", expand=True, padx=20, pady=(0, 8))
        self.table.grid_columnconfigure(1, weight=1)
        self.table.grid_columnconfigure(2, weight=1)

        # Header row
        for col, (text, w) in enumerate(
            [("Código", 80), ("Nombre", 0), ("Zona", 0), ("", 50)]
        ):
            if col == 3:
                continue
            hdr = ctk.CTkLabel(
                self.table,
                text=text,
                font=("Segoe UI", 11, "bold"),
                text_color="#8899AA",
            )
            hdr.grid(row=0, column=col, padx=4, pady=(8, 4), sticky="w")

        self._rows: list[dict] = []

        # Action buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 16))

        self.add_btn = ctk.CTkButton(
            btn_frame,
            text="Agregar",
            command=self._on_add,
            fg_color="#1E4D7A",
            hover_color="#2A6B9E",
            height=30,
            font=("Segoe UI", 12),
        )
        self.add_btn.pack(side="left", padx=(0, 6))

        self._status = ctk.CTkLabel(
            btn_frame, text="", font=("Segoe UI", 11), text_color="#4CAF50"
        )
        self._status.pack(side="right")

    def _load_vendors(self):
        try:
            vendors = self.client.get_vendors()
        except Exception as e:
            self._status.configure(text=f"Error: {e}", text_color="#E74C3C")
            return

        for row in self._rows:
            for w in row.values():
                w.destroy()
        self._rows.clear()

        for i, v in enumerate(vendors):
            bg = "#1e1e1e" if i % 2 == 0 else "#252525"
            row_data = {}

            code_lbl = ctk.CTkLabel(
                self.table,
                text=v["code"],
                font=("Segoe UI", 12),
                text_color="#ffffff",
                fg_color=bg,
                corner_radius=4,
            )
            code_lbl.grid(row=i + 1, column=0, padx=4, pady=2, sticky="ew")
            row_data["code"] = code_lbl

            name_lbl = ctk.CTkLabel(
                self.table,
                text=v["name"],
                font=("Segoe UI", 12),
                text_color="#ffffff",
                fg_color=bg,
                corner_radius=4,
            )
            name_lbl.grid(row=i + 1, column=1, padx=4, pady=2, sticky="ew")
            row_data["name"] = name_lbl

            zone_lbl = ctk.CTkLabel(
                self.table,
                text=v.get("zone") or "",
                font=("Segoe UI", 12),
                text_color="#8899AA",
                fg_color=bg,
                corner_radius=4,
            )
            zone_lbl.grid(row=i + 1, column=2, padx=4, pady=2, sticky="ew")
            row_data["zone"] = zone_lbl

            btns_frame = ctk.CTkFrame(self.table, fg_color="transparent")
            btns_frame.grid(row=i + 1, column=3, padx=4, pady=2)

            edit_btn = ctk.CTkButton(
                btns_frame,
                text="\u270e Editar",
                command=lambda c=v["code"]: self._edit_vendor(c),
                fg_color="#4D4D4D",
                hover_color="#666666",
                width=70,
                height=24,
                font=("Segoe UI", 10),
            )
            edit_btn.pack(side="left", padx=(0, 4))
            row_data["edit"] = edit_btn

            del_btn = ctk.CTkButton(
                btns_frame,
                text="\u2715 Eliminar",
                command=lambda c=v["code"]: self._confirm_delete(c),
                fg_color="#B03A2E",
                hover_color="#D1483A",
                width=80,
                height=24,
                font=("Segoe UI", 10),
            )
            del_btn.pack(side="left")
            row_data["delete"] = del_btn

            self._rows.append(row_data)

    def _on_add(self):
        self._open_form()

    def _edit_vendor(self, code: str):
        try:
            vendors = self.client.get_vendors()
        except Exception as e:
            self._status.configure(text=f"Error: {e}", text_color="#E74C3C")
            return
        v = next((x for x in vendors if x["code"] == code), None)
        if v:
            self._open_form(v)

    def _confirm_delete(self, code: str):
        win = ctk.CTkToplevel(self)
        win.title("Confirmar eliminación")
        win.geometry("360x140")
        win.resizable(False, False)
        win.grab_set()
        win.transient(self)
        win.configure(fg_color="#1A1D23")

        ctk.CTkLabel(
            win,
            text=f"\u00bfEliminar vendedor {code}?",
            font=("Segoe UI", 13),
            text_color="#ffffff",
        ).pack(fill="x", padx=20, pady=(20, 4))

        ctk.CTkLabel(
            win,
            text="Esta acci\u00f3n no se puede deshacer.",
            font=("Segoe UI", 11),
            text_color="#8899AA",
        ).pack(fill="x", padx=20, pady=(0, 16))

        btn_frame = ctk.CTkFrame(win, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20)

        ctk.CTkButton(
            btn_frame,
            text="Cancelar",
            command=win.destroy,
            fg_color="#4D4D4D",
            hover_color="#666666",
            height=30,
            font=("Segoe UI", 12),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_frame,
            text="Eliminar",
            command=lambda: self._do_delete(code, win),
            fg_color="#B03A2E",
            hover_color="#D1483A",
            height=30,
            font=("Segoe UI", 12),
        ).pack(side="left")

    def _do_delete(self, code: str, win: ctk.CTkToplevel):
        try:
            self.client.delete_vendor(code)
            win.destroy()
            self._status.configure(
                text=f"Vendedor {code} eliminado",
                text_color="#4CAF50",
            )
            self._load_vendors()
        except Exception as e:
            self._status.configure(text=f"Error: {e}", text_color="#E74C3C")

    def _open_form(self, vendor: dict | None = None):
        win = ctk.CTkToplevel(self)
        win.title("Editar Vendedor" if vendor else "Nuevo Vendedor")
        win.geometry("360x220")
        win.resizable(False, False)
        win.grab_set()
        win.transient(self)
        win.configure(fg_color="#1A1D23")

        container = ctk.CTkFrame(win, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)
        container.grid_columnconfigure(1, weight=1)

        row = 0
        ctk.CTkLabel(
            container,
            text="Código:",
            font=("Segoe UI", 12),
            text_color="#ffffff",
        ).grid(row=row, column=0, padx=(0, 8), pady=6, sticky="w")
        code_entry = ctk.CTkEntry(
            container,
            font=("Segoe UI", 12),
            height=32,
        )
        code_entry.grid(row=row, column=1, pady=6, sticky="ew")
        if vendor:
            code_entry.insert(0, vendor["code"])
            code_entry.configure(state="disabled")
        row += 1

        ctk.CTkLabel(
            container,
            text="Nombre:",
            font=("Segoe UI", 12),
            text_color="#ffffff",
        ).grid(row=row, column=0, padx=(0, 8), pady=6, sticky="w")
        name_entry = ctk.CTkEntry(
            container,
            font=("Segoe UI", 12),
            height=32,
        )
        name_entry.grid(row=row, column=1, pady=6, sticky="ew")
        if vendor:
            name_entry.insert(0, vendor["name"])
        row += 1

        ctk.CTkLabel(
            container,
            text="Zona:",
            font=("Segoe UI", 12),
            text_color="#ffffff",
        ).grid(row=row, column=0, padx=(0, 8), pady=6, sticky="w")
        zone_entry = ctk.CTkEntry(
            container,
            font=("Segoe UI", 12),
            height=32,
        )
        zone_entry.grid(row=row, column=1, pady=6, sticky="ew")
        if vendor:
            zone_entry.insert(0, vendor.get("zone") or "")
        row += 1

        def save():
            code = code_entry.get().strip() if not vendor else vendor["code"]
            name = name_entry.get().strip()
            zone = zone_entry.get().strip()
            if not code or not name:
                self._status.configure(
                    text="Código y nombre son requeridos", text_color="#E74C3C"
                )
                return
            try:
                if vendor:
                    self.client.update_vendor(code, name, zone)
                else:
                    self.client.create_vendor(code, name, zone)
                win.destroy()
                self._status.configure(
                    text="Guardado correctamente", text_color="#4CAF50"
                )
                self._load_vendors()
            except Exception as e:
                msg = str(e)
                if "409" in msg or "already exists" in msg:
                    self._status.configure(
                        text="Ese código ya existe", text_color="#E74C3C"
                    )
                else:
                    self._status.configure(
                        text=f"Error: {e}", text_color="#E74C3C"
                    )

        save_btn = ctk.CTkButton(
            container,
            text="Guardar",
            command=save,
            fg_color="#2ECC71",
            hover_color="#27AE60",
            height=32,
            font=("Segoe UI", 12, "bold"),
        )
        save_btn.grid(row=row, column=0, columnspan=2, pady=(12, 0))

        cancel_btn = ctk.CTkButton(
            container,
            text="Cancelar",
            command=win.destroy,
            fg_color="#4D4D4D",
            hover_color="#666666",
            height=32,
            font=("Segoe UI", 12),
        )
        cancel_btn.grid(row=row + 1, column=0, columnspan=2, pady=(6, 0))
