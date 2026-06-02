from __future__ import annotations

import threading
from collections.abc import Callable

import customtkinter as ctk

from ui.client import ApiClient
from ui.date_picker import DatePicker
from ui.date_utils import dmy_to_ymd, ymd_to_dmy
from ui.payment_utils import PAYMENT_DISPLAY, map_payments_to_columns

FIELD_WIDTH = 200

INCOME_KEYS = [
    "yape_eximp", "bcp_eximp", "yape_fredy", "bcp_fredy",
    "yape_reyna", "yape_andrea",
]
EXPENSE_KEYS = [
    "flete_1", "flete_2", "flete_3", "factura_1", "factura_2", "factura_3",
    "almuerzo", "viaticos", "devolucion", "prestamo", "recarga",
    "deuda_pendiente", "servicio",
]

DISPLAY_TO_VALUE = {v: k for k, v in PAYMENT_DISPLAY.items()}

EXPENSE_NAMES = ["(ninguno)"] + [PAYMENT_DISPLAY[k] for k in EXPENSE_KEYS]
INCOME_NAMES_NON_CASH = ["(ninguno)"] + [PAYMENT_DISPLAY[k] for k in INCOME_KEYS]


class EditForm(ctk.CTkToplevel):
    """Modal para editar / eliminar un movimiento existente."""

    def __init__(
        self,
        client: ApiClient,
        movement: dict,
        on_save_callback: Callable[[], None] | None = None,
    ):
        super().__init__()
        self.client = client
        self.movement = movement
        self.on_save_callback = on_save_callback
        self._is_expense = movement.get("type") == "expense"
        self._payment_rows: list[dict] = []
        self._setup_ui()
        self._prefill()

    def _setup_ui(self):
        self.title("Ferre Click — Editar Movimiento")
        self.geometry("860x540")
        self.resizable(False, False)
        self.grab_set()
        self.transient(self.master)

        self.configure(fg_color="#1A1D23")

        container = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0
        )
        container.pack(fill="both", expand=True, padx=30, pady=20)

        row = 0

        # ── Header ──
        label = "Ingreso" if not self._is_expense else "Egreso"
        ctk.CTkLabel(
            container,
            text=f"Editar {label}",
            font=("Segoe UI", 20, "bold"),
            text_color="#ffffff",
        ).grid(row=row, column=0, columnspan=4, pady=(0, 24), sticky="w")
        row += 1

        # ── Fecha ──
        ctk.CTkLabel(
            container,
            text="Fecha:",
            font=("Segoe UI", 13),
            text_color="#ffffff",
            width=80,
            anchor="w",
        ).grid(row=row, column=0, padx=(0, 8), pady=6, sticky="w")

        self.fecha_entry = ctk.CTkEntry(
            container,
            width=FIELD_WIDTH,
            height=36,
            border_color="#444444",
            placeholder_text="DD-MM-YYYY",
            font=("Segoe UI", 13),
        )
        self.fecha_entry.grid(row=row, column=1, pady=6, sticky="w")

        ctk.CTkButton(
            container,
            text="📅",
            width=36,
            height=36,
            fg_color="#4D4D4D",
            hover_color="#666666",
            font=("Segoe UI", 14),
            command=lambda: self._open_date_picker(),
        ).grid(row=row, column=2, padx=(4, 0), pady=6, sticky="w")
        row += 1

        # ── Concepto ──
        ctk.CTkLabel(
            container,
            text="Concepto:",
            font=("Segoe UI", 13),
            text_color="#ffffff",
            width=80,
            anchor="w",
        ).grid(row=row, column=0, padx=(0, 8), pady=6, sticky="w")

        self.concepto_entry = ctk.CTkEntry(
            container,
            width=FIELD_WIDTH + 80,
            height=36,
            border_color="#444444",
            font=("Segoe UI", 13),
        )
        self.concepto_entry.grid(
            row=row, column=1, columnspan=3, pady=6, sticky="w"
        )
        row += 1

        # ── Separator ──
        ctk.CTkLabel(
            container,
            text="Métodos de pago",
            font=("Segoe UI", 13, "bold"),
            text_color="#8899AA",
        ).grid(row=row, column=0, columnspan=4, pady=(16, 4), sticky="w")
        row += 1

        # ── 3 payment rows (Pago 1, Pago 2, Pago 3) ──
        for i in range(3):
            self._create_payment_row(container, row, i)
            row += 1

        # ── Spacer ──
        row += 1

        # ── Monto Final ──
        total_color = "#2ECC71" if not self._is_expense else "#ff6666"
        ctk.CTkLabel(
            container,
            text="Monto Final:",
            font=("Segoe UI", 14, "bold"),
            text_color="#ffffff",
            width=80,
            anchor="w",
        ).grid(row=row, column=0, padx=(0, 8), pady=(12, 4), sticky="w")

        self.monto_final = ctk.CTkEntry(
            container,
            width=FIELD_WIDTH,
            height=38,
            border_color="#444444",
            font=("Segoe UI", 15, "bold"),
            text_color=total_color,
            justify="center",
        )
        self.monto_final.grid(row=row, column=1, pady=(12, 4), sticky="w")
        self.monto_final.configure(state="readonly")
        row += 1

        # ── Status label ──
        self.status_label = ctk.CTkLabel(
            container,
            text="",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self.status_label.grid(
            row=row, column=0, columnspan=4, pady=(8, 2), sticky="w"
        )
        row += 1

        # ── Buttons ──
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.grid(
            row=row, column=0, columnspan=4, pady=(12, 4), sticky="ew"
        )
        btn_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.save_btn = ctk.CTkButton(
            btn_frame,
            text="Guardar",
            command=self._on_save,
            fg_color="#2ECC71",
            hover_color="#27AE60",
            height=42,
            font=("Segoe UI", 14, "bold"),
        )
        self.save_btn.grid(row=0, column=0, padx=(0, 6), sticky="ew")

        self.delete_btn = ctk.CTkButton(
            btn_frame,
            text="Eliminar",
            command=self._on_delete,
            fg_color="#B03A2E",
            hover_color="#7B241C",
            height=42,
            font=("Segoe UI", 14, "bold"),
        )
        self.delete_btn.grid(row=0, column=1, padx=(6, 6), sticky="ew")

        self.cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Cancelar",
            command=self.destroy,
            fg_color="#4D4D4D",
            hover_color="#666666",
            height=42,
            font=("Segoe UI", 14, "bold"),
        )
        self.cancel_btn.grid(row=0, column=2, padx=(6, 0), sticky="ew")

        # ── Center on parent ──
        self.update_idletasks()
        if self.master:
            mx = self.master.winfo_x()
            my = self.master.winfo_y()
            mw = self.master.winfo_width()
            mh = self.master.winfo_height()
            x = mx + (mw - 860) // 2
            y = my + (mh - 540) // 2
            self.geometry(f"+{x}+{y}")

    def _create_payment_row(
        self, parent: ctk.CTkFrame, row: int, index: int
    ):
        label_text = f"Pago {index + 1}:"

        ctk.CTkLabel(
            parent,
            text=label_text,
            font=("Segoe UI", 13),
            text_color="#ffffff",
            width=80,
            anchor="w",
        ).grid(row=row, column=0, padx=(0, 8), pady=6, sticky="w")

        # For income, Pago 1 = Efectivo (read-only)
        if not self._is_expense and index == 0:
            combo = ctk.CTkComboBox(
                parent,
                values=["Efectivo"],
                width=FIELD_WIDTH,
                height=36,
                border_color="#444444",
                font=("Segoe UI", 13),
                state="readonly",
            )
            combo.set("Efectivo")
        elif not self._is_expense:
            combo = ctk.CTkComboBox(
                parent,
                values=INCOME_NAMES_NON_CASH,
                width=FIELD_WIDTH,
                height=36,
                border_color="#444444",
                font=("Segoe UI", 13),
                state="readonly",
            )
            combo.set("(ninguno)")
        else:
            combo = ctk.CTkComboBox(
                parent,
                values=EXPENSE_NAMES,
                width=FIELD_WIDTH,
                height=36,
                border_color="#444444",
                font=("Segoe UI", 13),
                state="readonly",
            )
            combo.set("(ninguno)")

        combo.grid(row=row, column=1, pady=6, sticky="w")

        amount_entry = ctk.CTkEntry(
            parent,
            width=FIELD_WIDTH,
            height=36,
            border_color="#444444",
            placeholder_text="Monto",
            font=("Segoe UI", 13),
            state="disabled",
        )
        amount_entry.grid(row=row, column=2, padx=(8, 0), pady=6, sticky="w")

        row_data = {"combo": combo, "amount": amount_entry, "index": index}
        self._payment_rows.append(row_data)

        # Bind combo change (only if not fixed as Efectivo)
        if not (not self._is_expense and index == 0):
            combo.configure(
                command=lambda choice, c=combo, a=amount_entry: self._on_method_change(
                    c, a
                )
            )

    def _on_method_change(self, combo: ctk.CTkComboBox, amount: ctk.CTkEntry):
        value = combo.get()
        if value and value != "(ninguno)":
            amount.configure(state="normal")
        else:
            amount.configure(state="normal")
            amount.delete(0, "end")
            amount.configure(state="disabled")
        self._update_total()

    def _open_date_picker(self):
        initial = self.fecha_entry.get().strip() or ymd_to_dmy(
            self.movement.get("date", "")
        )
        DatePicker(
            self,
            callback=lambda d: (
                self.fecha_entry.delete(0, "end"),
                self.fecha_entry.insert(0, d),
            ),
            initial=initial,
        )

    def _prefill(self):
        mov = self.movement
        date_val = ymd_to_dmy(mov.get("date", ""))
        self.fecha_entry.insert(0, date_val)

        concept_val = mov.get("concept", "")
        self.concepto_entry.insert(0, concept_val)

        payments = mov.get("payments", [])
        col_map = map_payments_to_columns(payments, self._is_expense)

        for i, row_data in enumerate(self._payment_rows):
            combo = row_data["combo"]
            amount_entry = row_data["amount"]
            pay = col_map.get(2 + i)  # col 2 → Pago 1, 3 → Pago 2, 4 → Pago 3

            if pay:
                method_val = pay.get("method", "")
                amt = pay.get("amount", 0) or 0
                display_name = PAYMENT_DISPLAY.get(method_val, method_val)
                try:
                    combo.set(display_name)
                except Exception:
                    combo.set("(ninguno)")
                if combo.get() and combo.get() != "(ninguno)":
                    amount_entry.configure(state="normal")
                    amount_entry.delete(0, "end")
                    amount_entry.insert(0, f"{amt:.2f}")
            else:
                combo.set("(ninguno)")
                amount_entry.configure(state="disabled")

        self._update_total()

    def _update_total(self):
        total = 0.0
        for row_data in self._payment_rows:
            combo = row_data["combo"]
            amount_entry = row_data["amount"]
            if combo.get() and combo.get() != "(ninguno)":
                total += self._parse_amount(amount_entry.get())

        self.monto_final.configure(state="normal")
        self.monto_final.delete(0, "end")
        self.monto_final.insert(0, f"{total:.2f}")
        self.monto_final.configure(state="readonly")

    def _on_save(self):
        fecha = self.fecha_entry.get().strip()
        if not fecha:
            self._show_error("La fecha es obligatoria.")
            self.fecha_entry.focus()
            return

        concepto = self.concepto_entry.get().strip()
        if not concepto:
            self._show_error("El concepto es obligatorio.")
            self.concepto_entry.focus()
            return

        payments = []
        for i, row_data in enumerate(self._payment_rows):
            combo = row_data["combo"]
            amount_entry = row_data["amount"]
            display = combo.get()
            if not display or display == "(ninguno)":
                continue
            method_val = DISPLAY_TO_VALUE.get(display, display)
            amt = self._parse_amount(amount_entry.get())
            if amt > 0:
                payments.append(
                    {"method": method_val, "amount": amt, "sort_index": i}
                )

        if not payments:
            self._show_error("Debe haber al menos un método de pago.")
            return

        data = {
            "date": dmy_to_ymd(fecha),
            "concept": concepto,
            "type": self.movement.get("type", "income"),
            "payments": payments,
        }

        self._set_loading(True)
        mov_id = self.movement.get("id", 0)
        threading.Thread(
            target=self._save_thread, args=(mov_id, data), daemon=True
        ).start()

    def _save_thread(self, mov_id: int, data: dict):
        try:
            self.client.update_movement(mov_id, data)
            self.after(0, self._on_save_success)
        except Exception as e:
            msg = str(e)
            self.after(
                0,
                lambda m=msg: (
                    self._show_error_detail(m)
                    if "422" in m
                    else self._show_error(f"Error al guardar: {m}")
                ),
            )

    def _on_save_success(self):
        self._show_success("Movimiento actualizado correctamente")
        if self.on_save_callback:
            self.on_save_callback()
        self.after(600, self.destroy)

    # ── Delete ──

    def _on_delete(self):
        confirm = ctk.CTkToplevel(self)
        confirm.title("Confirmar eliminación")
        confirm.geometry("380x180")
        confirm.resizable(False, False)
        confirm.grab_set()
        confirm.transient(self)

        confirm.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            confirm,
            text="¿Está seguro de eliminar este movimiento?",
            font=("Segoe UI", 14),
            text_color="#ffffff",
        ).grid(row=0, column=0, padx=30, pady=(30, 10))

        ctk.CTkLabel(
            confirm,
            text="Esta acción no se puede deshacer.",
            font=("Segoe UI", 12),
            text_color="#E74C3C",
        ).grid(row=1, column=0, padx=30, pady=(0, 20))

        btn_frame = ctk.CTkFrame(confirm, fg_color="transparent")
        btn_frame.grid(row=2, column=0, pady=(0, 20))

        def _do_delete():
            confirm.destroy()
            self._set_loading(True)
            mov_id = self.movement.get("id", 0)
            threading.Thread(
                target=self._delete_thread, args=(mov_id,), daemon=True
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

    def _delete_thread(self, mov_id: int):
        try:
            self.client.delete_movement(mov_id)
            self.after(0, self._on_delete_success)
        except Exception as e:
            msg = str(e)
            self.after(
                0,
                lambda m=msg: (
                    self._show_error_detail(m)
                    if "422" in m
                    else self._show_error(f"Error al eliminar: {m}")
                ),
            )

    def _on_delete_success(self):
        self._show_success("Movimiento eliminado")
        if self.on_save_callback:
            self.on_save_callback()
        self.after(600, self.destroy)

    # ── Helpers ──

    @staticmethod
    def _parse_amount(value: str) -> float:
        cleaned = value.strip().replace(",", ".")
        if not cleaned:
            return 0.0
        try:
            return max(0.0, float(cleaned))
        except ValueError:
            return 0.0

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self.save_btn.configure(
            state=state, text="⏳ Guardando…" if loading else "Guardar"
        )
        self.delete_btn.configure(state=state)
        self.cancel_btn.configure(state=state)
        if loading:
            self.status_label.configure(
                text="⏳ Procesando…", text_color="#8899AA"
            )

    def _show_success(self, msg: str):
        self.status_label.configure(text=f"✓ {msg}", text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"✗ {msg}", text_color="#E74C3C")

    def _show_error_detail(self, msg: str):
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
