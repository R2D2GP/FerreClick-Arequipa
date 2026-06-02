from __future__ import annotations

import threading

import customtkinter as ctk

from ui.client import ApiClient
from ui.payment_utils import PAYMENT_DISPLAY, map_payments_to_columns
from ui.pos_edit_form import EditForm
from ui.pos_expense_form import ExpenseForm
from ui.pos_income_form import IncomeForm

ACCENT = "#1E4D7A"
ACCENT_HOVER = "#2A6BAA"


class POSFrame(ctk.CTkFrame):
    """Pantalla principal del módulo Caja Tienda (POS).

    Muestra movimientos agrupados por fecha con opciones de
    navegación a reportes, creación y edición de movimientos.
    """

    def __init__(self, parent: ctk.CTkFrame, client: ApiClient, app):
        super().__init__(parent)
        self.client = client
        self.app = app
        self.groups: list[dict] = []
        self._group_widgets: list[dict] = []
        self._setup_ui()
        self._load_movements()

    # ── UI Setup ────────────────────────────────────────────────────────

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._create_header()
        self._create_subheader()
        self._create_body()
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
            text="Punto de Venta",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        ).grid(row=0, column=2, padx=(0, 4), pady=8, sticky="w")

        self.report_btn = ctk.CTkButton(
            bar,
            text="Reportes",
            command=self._on_report,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            height=28,
            font=("Segoe UI", 12),
        )
        self.report_btn.grid(row=0, column=3, padx=(2, 2), pady=5)

        self.back_btn = ctk.CTkButton(
            bar,
            text="← Volver",
            command=self._on_back,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=80,
            height=28,
            font=("Segoe UI", 12),
        )
        self.back_btn.grid(row=0, column=4, padx=(2, 8), pady=5)

    def _create_subheader(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=1, column=0, padx=20, pady=(4, 6), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            bar,
            text="Registro de movimientos",
            font=("Segoe UI", 15, "bold"),
            text_color="#ffffff",
        ).grid(row=0, column=0, padx=(16, 10), pady=12, sticky="w")

        self.income_btn = ctk.CTkButton(
            bar,
            text="+ Nuevo Ingreso",
            command=self._on_new_income,
            fg_color="#2ECC71",
            hover_color="#27AE60",
            height=36,
            font=("Segoe UI", 13, "bold"),
        )
        self.income_btn.grid(row=0, column=1, padx=4, pady=10)

        self.expense_btn = ctk.CTkButton(
            bar,
            text="+ Nuevo Egreso",
            command=self._on_new_expense,
            fg_color="#E74C3C",
            hover_color="#C0392B",
            height=36,
            font=("Segoe UI", 13, "bold"),
        )
        self.expense_btn.grid(row=0, column=2, padx=(4, 16), pady=10)

    def _create_body(self):
        self.body = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0
        )
        self.body.grid(row=2, column=0, padx=20, pady=(4, 8), sticky="nsew")
        self.body.grid_columnconfigure(0, weight=1)

    def _create_status_label(self):
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self.status_label.grid(row=3, column=0, pady=(0, 14))

    # ── Data Loading ────────────────────────────────────────────────────

    def _load_movements(self):
        self._set_loading(True)
        threading.Thread(target=self._fetch_movements, daemon=True).start()

    def _fetch_movements(self):
        try:
            from datetime import date, timedelta
            until = date.today()
            since = until - timedelta(days=90)
            result = self.client.get_movements_grouped(
                date_from=since.isoformat(),
                date_to=until.isoformat(),
            )
            groups = result.get("groups", [])
            self.after(0, lambda: self._render_groups(groups))
        except Exception as e:
            msg = str(e)
            self.after(0, lambda m=msg: (
                self._show_error_detail(m) if "422" in m
                else self._show_error(f"Error al cargar: {m}")
            ))

    def _render_groups(self, groups: list[dict]):
        """Render date-grouped movements into the scrollable body."""
        self.groups = groups

        # Clear existing widgets
        for gw in self._group_widgets:
            for w in gw.values():
                w.destroy()
        self._group_widgets.clear()

        if not groups:
            self._show_empty_state()
            self._set_loading(False)
            return

        for group_idx, group in enumerate(groups):
            self._create_date_group(group_idx, group)

        self._set_loading(False)
        count = sum(len(g.get("items", [])) for g in groups)
        self.status_label.configure(
            text=f"✓ {count} movimiento(s) en {len(groups)} día(s)",
            text_color="#4CAF50",
        )

    def _create_date_group(self, group_idx: int, group: dict):
        """Create a single date-group card with its movements."""
        date_str = group.get("date", "")
        movements = group.get("items", [])

        # Group container
        group_frame = ctk.CTkFrame(
            self.body, corner_radius=10, fg_color="#2b2b2b"
        )
        group_frame.grid(
            row=group_idx, column=0, sticky="ew", pady=(0, 10)
        )
        group_frame.grid_columnconfigure(1, weight=1)

        # ── Date header row ──
        date_label = ctk.CTkLabel(
            group_frame,
            text=f"  {self._format_date(date_str)}",
            font=("Segoe UI", 14, "bold"),
            text_color="#ffffff",
        )
        date_label.grid(row=0, column=0, padx=(14, 4), pady=(10, 4), sticky="w")

        # Delete date group button
        del_date_btn = ctk.CTkButton(
            group_frame,
            text="✕",
            width=32,
            height=28,
            fg_color="#B03A2E",
            hover_color="#7B241C",
            font=("Segoe UI", 12, "bold"),
            command=lambda d=date_str: self._on_delete_date_group(d),
        )
        del_date_btn.grid(row=0, column=2, padx=(4, 14), pady=(10, 4), sticky="e")

        # ── Column headers ──
        header_frame = ctk.CTkFrame(group_frame, fg_color="#333333", corner_radius=0)
        header_frame.grid(row=1, column=0, columnspan=7, sticky="ew", padx=0)
        header_frame.grid_columnconfigure(1, weight=1)

        for c_idx, text in [
            (0, "Ord"),
            (1, "Concepto"),
            (2, "Pago 1"),
            (3, "Pago 2"),
            (4, "Pago 3"),
            (5, "Total"),
            (6, "Acción"),
        ]:
            sticky = "w"
            if c_idx in (2, 3, 4, 5, 6):
                sticky = "ew"
            match c_idx:
                case 0:
                    h_pad = (4, 2)
                case 1:
                    h_pad = (30, 4)
                case _:
                    h_pad = (4, 4)
            lbl = ctk.CTkLabel(
                header_frame,
                text=text,
                font=("Segoe UI", 11, "bold"),
                text_color="#ffffff",
                fg_color="#333333",
                pady=5,
            )
            lbl.grid(row=0, column=c_idx, padx=h_pad, pady=5, sticky=sticky)
            if c_idx in (1, 2, 3, 4, 5):
                header_frame.grid_columnconfigure(c_idx, weight=1, minsize=90)

        # ── Movement rows ──
        for mov_idx, mov in enumerate(movements):
            self._create_movement_row(
                group_frame, mov_idx, mov, len(movements), group_idx
            )

        self._group_widgets.append({"frame": group_frame})

    def _create_movement_row(
        self,
        parent: ctk.CTkFrame,
        mov_idx: int,
        mov: dict,
        total_movements: int,
        group_idx: int,
    ):
        """Create a single movement row inside a date group."""
        is_expense = mov.get("type") == "expense"
        row_bg = "#1e1e1e" if mov_idx % 2 == 0 else "#252525"
        text_color = "#ff6666" if is_expense else "#ffffff"
        pay_bg = row_bg

        row_frame = ctk.CTkFrame(
            parent, fg_color=row_bg, corner_radius=0, height=36
        )
        row_frame.grid(
            row=mov_idx + 2, column=0, columnspan=7, sticky="ew", pady=0
        )
        for c in (1, 2, 3, 4, 5):
            row_frame.grid_columnconfigure(c, weight=1, minsize=90)

        mov_id = mov.get("id", 0)
        is_first = mov_idx == 0
        is_last = mov_idx == total_movements - 1

        # ── Order buttons ──
        order_frame = ctk.CTkFrame(row_frame, fg_color=row_bg, corner_radius=0)
        order_frame.grid(row=0, column=0, padx=(4, 2), pady=2, sticky="w")

        btn_up = ctk.CTkButton(
            order_frame,
            text="▲",
            width=26,
            height=22,
            fg_color="#4D4D4D",
            hover_color="#666666",
            font=("Segoe UI", 9),
            state="disabled" if is_first else "normal",
            command=lambda mid=mov_id: self._on_move_up(mid, group_idx, mov_idx),
        )
        btn_up.grid(row=0, column=0, padx=(0, 1))

        btn_down = ctk.CTkButton(
            order_frame,
            text="▼",
            width=26,
            height=22,
            fg_color="#4D4D4D",
            hover_color="#666666",
            font=("Segoe UI", 9),
            state="disabled" if is_last else "normal",
            command=lambda mid=mov_id: self._on_move_down(mid, group_idx, mov_idx),
        )
        btn_down.grid(row=0, column=1, padx=(1, 0))

        # ── Concept ──
        ctk.CTkLabel(
            row_frame,
            text=mov.get("concept", ""),
            font=("Segoe UI", 12),
            text_color=text_color,
            fg_color=row_bg,
            padx=8,
            pady=3,
            anchor="w",
        ).grid(row=0, column=1, padx=(6, 4), pady=3, sticky="w")

        # ── Payment cells mapped by method ──
        payments = mov.get("payments", [])
        col_map = map_payments_to_columns(payments, is_expense)
        for col in (2, 3, 4):
            p = col_map.get(col)
            if p:
                amt_val = p.get("amount", 0) or 0
                amt_text = f"S/ {amt_val:,.2f}" if not is_expense else f"-S/ {abs(amt_val):,.2f}"
                method = p.get("method", "")
                disp = PAYMENT_DISPLAY.get(method, method)
                cell = ctk.CTkFrame(row_frame, fg_color=pay_bg, corner_radius=0)
                cell.grid(row=0, column=col, padx=(4, 4), pady=4, sticky="ew")
                cell.grid_columnconfigure(0, weight=1)
                content = ctk.CTkFrame(cell, fg_color=pay_bg, corner_radius=0)
                content.pack(expand=True)
                ctk.CTkLabel(
                    content,
                    text=amt_text,
                    font=("Segoe UI", 11, "bold"),
                    text_color=text_color,
                    fg_color=pay_bg,
                ).pack(side="left", padx=(0, 4))
                ctk.CTkLabel(
                    content,
                    text=disp,
                    font=("Segoe UI", 11),
                    text_color="#AAAAAA",
                    fg_color=pay_bg,
                ).pack(side="left")
            else:
                ctk.CTkLabel(
                    row_frame,
                    text="",
                    font=("Segoe UI", 11),
                    fg_color=pay_bg,
                ).grid(row=0, column=col, sticky="ns")

        # ── Total ──
        total = mov.get("total", 0) or 0
        total_str = f"S/ {total:,.2f}" if not is_expense else f"-S/ {abs(total):,.2f}"
        ctk.CTkLabel(
            row_frame,
            text=total_str,
            font=("Segoe UI", 12, "bold"),
            text_color=text_color,
            fg_color=row_bg,
            padx=6,
            pady=3,
            anchor="e",
        ).grid(row=0, column=5, padx=(4, 4), pady=3, sticky="e")

        # ── Modify button ──
        mod_btn = ctk.CTkButton(
            row_frame,
            text="Modificar",
            command=lambda mid=mov_id: self._on_edit_movement(mid),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=80,
            height=26,
            font=("Segoe UI", 11),
        )
        mod_btn.grid(row=0, column=6, padx=(4, 8), pady=3, sticky="e")

    # ── Formatting helpers ──────────────────────────────────────────────

    @staticmethod
    def _format_date(date_str: str) -> str:
        """Format YYYY-MM-DD to DD-MM-YYYY for display."""
        try:
            parts = date_str.split("-")
            if len(parts) == 3:
                return f"{parts[2]}-{parts[1]}-{parts[0]}"
        except Exception:
            pass
        return date_str

    # ── Empty / Error states ────────────────────────────────────────────

    def _show_empty_state(self):
        frame = ctk.CTkFrame(
            self.body, fg_color="#1e1e1e", corner_radius=10, height=160
        )
        frame.grid(row=0, column=0, sticky="ew", pady=(10, 0))
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame,
            text="📭  No hay movimientos",
            font=("Segoe UI", 16),
            text_color="#8899AA",
        ).grid(row=0, column=0, padx=20, pady=(40, 4))

        ctk.CTkLabel(
            frame,
            text='Use "Nuevo Ingreso" o "Nuevo Egreso" para comenzar.',
            font=("Segoe UI", 12),
            text_color="#666666",
        ).grid(row=1, column=0, padx=20, pady=(0, 40))

        self._group_widgets.append({"frame": frame})

    # ── Actions ─────────────────────────────────────────────────────────

    def _on_new_income(self):
        def on_created():
            self._load_movements()

        IncomeForm(self.client, on_save_callback=on_created)

    def _on_new_expense(self):
        def on_created():
            self._load_movements()

        ExpenseForm(self.client, on_save_callback=on_created)

    def _on_edit_movement(self, movement_id: int):
        def on_updated():
            self._load_movements()

        # Find movement data from our groups
        mov_data = self._find_movement(movement_id)
        if mov_data:
            EditForm(
                self.client,
                movement=mov_data,
                on_save_callback=on_updated,
            )

    def _find_movement(self, movement_id: int) -> dict | None:
        for group in self.groups:
            for mov in group.get("items", []):
                if mov.get("id") == movement_id:
                    return mov
        return None

    def _on_move_up(self, movement_id: int, group_idx: int, mov_idx: int):
        if mov_idx <= 0:
            return
        self._reorder_movement(movement_id, mov_idx - 1)

    def _on_move_down(self, movement_id: int, group_idx: int, mov_idx: int):
        group = self.groups[group_idx]
        movements = group.get("items", [])
        if mov_idx >= len(movements) - 1:
            return
        self._reorder_movement(movement_id, mov_idx + 1)

    def _reorder_movement(self, movement_id: int, new_order: int):
        self._set_loading(True)
        threading.Thread(
            target=self._reorder_thread,
            args=(movement_id, new_order),
            daemon=True,
        ).start()

    def _reorder_thread(self, movement_id: int, new_order: int):
        try:
            self.client.reorder_movement(movement_id, new_order)
            self.after(0, self._load_movements)
        except Exception as e:
            msg = str(e)
            self.after(0, lambda m=msg: (
                self._show_error_detail(m) if "422" in m
                else self._show_error(f"Error al reordenar: {m}")
            ))

    def _on_delete_date_group(self, date_str: str):
        confirm = ctk.CTkToplevel(self)
        confirm.title("Confirmar")
        confirm.geometry("380x180")
        confirm.resizable(False, False)
        confirm.grab_set()
        confirm.transient(self)

        confirm.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            confirm,
            text="¿Eliminar todos los movimientos del",
            font=("Segoe UI", 14),
            text_color="#ffffff",
        ).grid(row=0, column=0, padx=30, pady=(30, 2))

        ctk.CTkLabel(
            confirm,
            text=f"día {self._format_date(date_str)}?",
            font=("Segoe UI", 14),
            text_color="#ffffff",
        ).grid(row=1, column=0, padx=30, pady=(0, 6))

        ctk.CTkLabel(
            confirm,
            text="Esta acción no se puede deshacer.",
            font=("Segoe UI", 12),
            text_color="#E74C3C",
        ).grid(row=2, column=0, padx=30, pady=(0, 16))

        btn_frame = ctk.CTkFrame(confirm, fg_color="transparent")
        btn_frame.grid(row=3, column=0, pady=(0, 20))

        def _do_delete():
            confirm.destroy()
            self._set_loading(True)
            threading.Thread(
                target=self._delete_date_group_thread,
                args=(date_str,),
                daemon=True,
            ).start()

        ctk.CTkButton(
            btn_frame,
            text="Eliminar",
            fg_color="#B03A2E",
            hover_color="#7B241C",
            command=_do_delete,
            width=100,
            font=("Segoe UI", 13),
        ).grid(row=0, column=0, padx=8)

        ctk.CTkButton(
            btn_frame,
            text="Cancelar",
            fg_color="#4D4D4D",
            hover_color="#666666",
            command=confirm.destroy,
            width=100,
            font=("Segoe UI", 13),
        ).grid(row=0, column=1, padx=8)

    def _delete_date_group_thread(self, date_str: str):
        try:
            self.client.delete_date_group(date_str)
            self.after(0, self._load_movements)
        except Exception as e:
            msg = str(e)
            self.after(0, lambda m=msg: (
                self._show_error_detail(m) if "422" in m
                else self._show_error(f"Error al eliminar grupo: {m}")
            ))

    def _on_report(self):
        self.app.show_pos_report()

    def _on_back(self):
        self.app.show_dashboard()

    # ── Loading / Status ────────────────────────────────────────────────

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self.income_btn.configure(state=state)
        self.expense_btn.configure(state=state)
        self.report_btn.configure(state=state)
        self.back_btn.configure(state=state)
        if loading:
            self.status_label.configure(
                text="⏳ Cargando movimientos…", text_color="#8899AA"
            )

    def _show_success(self, msg: str):
        self.status_label.configure(text=f"✓ {msg}", text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"✗ {msg}", text_color="#E74C3C")

    def _show_error_detail(self, msg: str):
        """Show a copiable modal with the full error detail (for 422s)."""
        self._set_loading(False)
        win = ctk.CTkToplevel(self)
        win.title("Detalle del error")
        win.geometry("640x360")
        win.resizable(True, True)
        win.grab_set()
        win.transient(self)
        win.configure(fg_color="#1A1D23")

        ctk.CTkLabel(
            win,
            text="Error HTTP 422 — Valores inválidos enviados al servidor",
            font=("Segoe UI", 13, "bold"),
            text_color="#E74C3C",
        ).pack(padx=20, pady=(20, 4), anchor="w")

        ctk.CTkLabel(
            win,
            text="Seleccioná el texto abajo y copialo con Ctrl+C para reportarlo:",
            font=("Segoe UI", 11),
            text_color="#8899AA",
        ).pack(padx=20, pady=(0, 10), anchor="w")

        textbox = ctk.CTkTextbox(
            win,
            wrap="word",
            font=("Consolas", 11),
            fg_color="#1e1e1e",
            text_color="#ffffff",
            border_width=1,
            border_color="#444444",
        )
        textbox.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        textbox.insert("0.0", msg)
        textbox.configure(state="disabled")

        ctk.CTkButton(
            win,
            text="Cerrar",
            command=win.destroy,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=120,
            height=32,
            font=("Segoe UI", 13),
        ).pack(pady=(0, 16))

