from __future__ import annotations

import threading
from collections.abc import Callable

import customtkinter as ctk

from ui.client import ApiClient
from ui.date_picker import DatePicker
from ui.date_utils import dmy_to_ymd, today_dmy
from ui.payment_utils import PAYMENT_DISPLAY

INCOME_KEYS = [
    "yape_eximp", "bcp_eximp", "yape_fredy", "bcp_fredy",
    "yape_reyna", "yape_andrea",
]

DISPLAY_TO_VALUE = {v: k for k, v in PAYMENT_DISPLAY.items()}

INCOME_NAMES_NON_CASH = ["(ninguno)"] + [PAYMENT_DISPLAY[k] for k in INCOME_KEYS]

FIELD_WIDTH = 200


class IncomeForm(ctk.CTkToplevel):
    """Modal para crear un nuevo ingreso (Caja Tienda)."""

    def __init__(
        self,
        client: ApiClient,
        on_save_callback: Callable[[], None] | None = None,
    ):
        super().__init__()
        self.client = client
        self.on_save_callback = on_save_callback
        self._setup_ui()
        self.fecha_entry.insert(0, today_dmy())
        self._bind_events()

    def _setup_ui(self):
        self.title("Ferre Click — Nuevo Ingreso")
        self.geometry("850x580")
        self.resizable(False, False)
        self.grab_set()
        self.transient(self.master)

        self.configure(fg_color="#1A1D23")

        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=20)

        row = 0

        ctk.CTkLabel(
            container,
            text="Nuevo Ingreso",
            font=("Segoe UI", 20, "bold"),
            text_color="#ffffff",
        ).grid(row=row, column=0, columnspan=4, pady=(0, 24), sticky="w")
        row += 1

        # Fecha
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

        # Concepto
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
            placeholder_text="Descripción del ingreso",
            font=("Segoe UI", 13),
        )
        self.concepto_entry.grid(
            row=row, column=1, columnspan=3, pady=6, sticky="w"
        )
        row += 1

        # Separator
        ctk.CTkLabel(
            container,
            text="Métodos de pago",
            font=("Segoe UI", 13, "bold"),
            text_color="#8899AA",
        ).grid(row=row, column=0, columnspan=4, pady=(16, 4), sticky="w")
        row += 1

        # Pago 1 = Efectivo (always)
        ctk.CTkLabel(
            container,
            text="Pago 1:",
            font=("Segoe UI", 13),
            text_color="#ffffff",
            width=80,
            anchor="w",
        ).grid(row=row, column=0, padx=(0, 8), pady=6, sticky="w")

        self.efectivo_entry = ctk.CTkEntry(
            container,
            width=FIELD_WIDTH,
            height=36,
            border_color="#444444",
            placeholder_text="0.00",
            font=("Segoe UI", 13),
        )
        self.efectivo_entry.grid(row=row, column=1, pady=6, sticky="w")

        ctk.CTkLabel(
            container,
            text="Efectivo",
            font=("Segoe UI", 12),
            text_color="#AAAAAA",
        ).grid(row=row, column=2, padx=(4, 0), pady=6, sticky="w")
        row += 1

        # Pago 2
        self._create_payment_row(container, row, "Pago 2:", 2)
        row += 1

        # Pago 3
        self._create_payment_row(container, row, "Pago 3:", 3)
        row += 1

        # Spacer
        row += 1

        # Monto Final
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
            text_color="#2ECC71",
            justify="center",
        )
        self.monto_final.grid(row=row, column=1, pady=(12, 4), sticky="w")
        self.monto_final.insert(0, "0.00")
        self.monto_final.configure(state="readonly")
        row += 1

        # Status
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

        # Buttons
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.grid(
            row=row, column=0, columnspan=4, pady=(12, 4), sticky="ew"
        )
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        self.save_btn = ctk.CTkButton(
            btn_frame,
            text="Agregar",
            command=self._on_save,
            fg_color="#2ECC71",
            hover_color="#27AE60",
            height=42,
            font=("Segoe UI", 14, "bold"),
        )
        self.save_btn.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        self.cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Cancelar",
            command=self.destroy,
            fg_color="#E74C3C",
            hover_color="#C0392B",
            height=42,
            font=("Segoe UI", 14, "bold"),
        )
        self.cancel_btn.grid(row=0, column=1, padx=(8, 0), sticky="ew")

        # Center
        self.update_idletasks()
        if self.master:
            mx = self.master.winfo_x()
            my = self.master.winfo_y()
            mw = self.master.winfo_width()
            mh = self.master.winfo_height()
            x = mx + (mw - 850) // 2
            y = my + (mh - 580) // 2
            self.geometry(f"+{x}+{y}")

    def _create_payment_row(
        self, parent: ctk.CTkFrame, row: int, label: str, tipo: int
    ):
        ctk.CTkLabel(
            parent,
            text=label,
            font=("Segoe UI", 13),
            text_color="#ffffff",
            width=80,
            anchor="w",
        ).grid(row=row, column=0, padx=(0, 8), pady=6, sticky="w")

        combo = ctk.CTkComboBox(
            parent,
            values=INCOME_NAMES_NON_CASH,
            width=FIELD_WIDTH,
            height=36,
            border_color="#444444",
            font=("Segoe UI", 13),
            state="readonly",
        )
        combo.grid(row=row, column=1, pady=6, sticky="w")
        combo.set("(ninguno)")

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

        setattr(self, f"_tipo{tipo}_combo", combo)
        setattr(self, f"_tipo{tipo}_amount", amount_entry)

        combo.configure(
            command=lambda choice, c=combo, a=amount_entry: self._on_method_change(
                c, a
            )
        )

    def _on_method_change(self, combo: ctk.CTkComboBox, amount: ctk.CTkEntry):
        value = combo.get()
        if value and value != "(ninguno)":
            amount.configure(state="normal")
            amount.focus()
        else:
            amount.configure(state="disabled")
            amount.delete(0, "end")
            amount.configure(state="disabled")
        self._update_total()

    def _open_date_picker(self):
        initial = self.fecha_entry.get().strip() or today_dmy()
        DatePicker(
            self,
            callback=lambda d: (
                self.fecha_entry.delete(0, "end"),
                self.fecha_entry.insert(0, d),
            ),
            initial=initial,
        )

    def _bind_events(self):
        self.fecha_entry.focus()
        self.fecha_entry.bind("<Return>", lambda _: self.concepto_entry.focus())
        self.concepto_entry.bind("<Return>", lambda _: self.efectivo_entry.focus())
        self.efectivo_entry.bind("<Return>", lambda _: self._focus_next_payment())
        self.efectivo_entry.bind(
            "<KeyRelease>", lambda _: self._update_total()
        )

        for tipo in [2, 3]:
            amt = getattr(self, f"_tipo{tipo}_amount", None)
            if amt:
                amt.bind("<KeyRelease>", lambda _: self._update_total())
                amt.bind("<Return>", lambda _: self._focus_next_payment())

    def _focus_next_payment(self):
        for tipo in [2, 3]:
            combo = getattr(self, f"_tipo{tipo}_combo", None)
            if combo and combo.get() and combo.get() != "(ninguno)":
                amt = getattr(self, f"_tipo{tipo}_amount", None)
                if amt:
                    amt.focus()
                    return
        self._on_save()

    def _update_total(self):
        total = self._parse_amount(self.efectivo_entry.get())

        for tipo in [2, 3]:
            combo = getattr(self, f"_tipo{tipo}_combo", None)
            amt_entry = getattr(self, f"_tipo{tipo}_amount", None)
            if combo and combo.get() != "(ninguno)" and amt_entry:
                total += self._parse_amount(amt_entry.get())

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

        efectivo = self._parse_amount(self.efectivo_entry.get())
        if efectivo > 0:
            payments.append(
                {"method": "efectivo", "amount": efectivo, "sort_index": 0}
            )

        for tipo in [2, 3]:
            combo = getattr(self, f"_tipo{tipo}_combo", None)
            amt_entry = getattr(self, f"_tipo{tipo}_amount", None)
            if not combo or not amt_entry:
                continue
            display = combo.get()
            if not display or display == "(ninguno)":
                continue
            method_val = DISPLAY_TO_VALUE.get(display)
            amt = self._parse_amount(amt_entry.get())
            if method_val and amt > 0:
                payments.append(
                    {"method": method_val, "amount": amt, "sort_index": tipo - 1}
                )

        if not payments:
            self._show_error("Debe ingresar al menos un método de pago.")
            return

        data = {
            "date": dmy_to_ymd(fecha),
            "concept": concepto,
            "type": "income",
            "payments": payments,
        }

        self._set_loading(True)
        threading.Thread(
            target=self._save_thread, args=(data,), daemon=True
        ).start()

    def _save_thread(self, data: dict):
        try:
            self.client.create_movement(data)
            self.after(0, self._on_save_success)
        except Exception as e:
            self.after(
                0,
                lambda msg=str(e): self._show_error(f"Error al crear: {msg}"),
            )

    def _on_save_success(self):
        self._show_success("Ingreso creado correctamente")
        if self.on_save_callback:
            self.on_save_callback()
        self.after(600, self.destroy)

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
            state=state, text="⏳ Agregando…" if loading else "Agregar"
        )
        self.cancel_btn.configure(state=state)
        if loading:
            self.status_label.configure(
                text="⏳ Guardando ingreso…", text_color="#8899AA"
            )

    def _show_success(self, msg: str):
        self.status_label.configure(text=f"✓ {msg}", text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"✗ {msg}", text_color="#E74C3C")
