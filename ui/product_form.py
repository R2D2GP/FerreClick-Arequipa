from __future__ import annotations

import threading
from collections.abc import Callable

import customtkinter as ctk

from ui.client import ApiClient

FIELD_WIDTH = 260


class ProductForm(ctk.CTkToplevel):
    """Modal dialog for creating or editing a product.

    Usage:
        ProductForm(client)              # create mode
        ProductForm(client, product=p)   # edit mode (pre-fills fields)
    """

    def __init__(
        self,
        client: ApiClient,
        product: dict | None = None,
        on_save_callback: Callable[[], None] | None = None,
    ):
        super().__init__()
        self.client = client
        self.product = product
        self.on_save_callback = on_save_callback
        self.is_edit = product is not None
        self._setup_ui()
        self._bind_events()

    def _setup_ui(self):
        title = "Editar Producto" if self.is_edit else "Nuevo Producto"
        self.title(f"Ferre Click — {title}")
        self.geometry("500x600")
        self.resizable(False, False)
        self.grab_set()
        self.transient(self.master)  # type: ignore[arg-type]

        self.configure(fg_color="#1A1D23")

        # ── Main scrollable container ──
        container = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0
        )
        container.pack(fill="both", expand=True, padx=20, pady=20)
        container.grid_columnconfigure(1, weight=1)

        row = 0

        # ── Header ──
        icon = "✏️" if self.is_edit else "➕"
        ctk.CTkLabel(
            container,
            text=f"{icon}  {title}",
            font=("Segoe UI", 18, "bold"),
            text_color="#ffffff",
        ).grid(row=row, column=0, columnspan=2, pady=(0, 20), sticky="w")
        row += 1

        # ── Fields ──
        self._field_nombre = self._add_field(
            container, "Nombre *", row, required=True
        )
        row += 1

        self._field_marca = self._add_field(container, "Marca", row)
        row += 1

        self._field_precio = self._add_field(
            container, "Precio (S/)", row, number=True
        )
        row += 1

        self._field_stock = self._add_field(
            container, "Stock", row, number=True
        )
        row += 1

        self._field_categoria = self._add_field(container, "Categoría", row)
        row += 1

        self._field_barcode = self._add_field(container, "Código de Barras", row)
        row += 1

        self._field_unidad = self._add_field(
            container, "Unidad", row, default="UND"
        )
        row += 1

        self._field_cant_bolsita = self._add_field(
            container, "Cant. por Bolsita", row, number=True, optional=True
        )
        row += 1

        self._field_cant_bolson = self._add_field(
            container, "Cant. por Bolsón", row, number=True, optional=True
        )
        row += 1

        # Source — read-only
        source_val = (self.product or {}).get("source", "manual")
        self._field_source = self._add_field(
            container, "Source", row, default=source_val, readonly=True
        )
        row += 1

        # ── Status label ──
        self.status_label = ctk.CTkLabel(
            container,
            text="",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self.status_label.grid(
            row=row, column=0, columnspan=2, pady=(10, 5), sticky="w"
        )
        row += 1

        # ── Buttons ──
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.grid(row=row, column=0, columnspan=2, pady=(10, 5), sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        self.save_btn = ctk.CTkButton(
            btn_frame,
            text="Guardar",
            command=self._on_save,
            fg_color="#2ECC71",
            hover_color="#27AE60",
            height=40,
            font=("Segoe UI", 14, "bold"),
        )
        self.save_btn.grid(row=0, column=0, padx=(0, 6), sticky="ew")

        self.cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Cancelar",
            command=self.destroy,
            fg_color="#E74C3C",
            hover_color="#C0392B",
            height=40,
            font=("Segoe UI", 14, "bold"),
        )
        self.cancel_btn.grid(row=0, column=1, padx=(6, 0), sticky="ew")

        # ── Pre-fill in edit mode ──
        if self.is_edit and self.product:
            self._prefill(self.product)

        # Center on parent
        self.update_idletasks()
        if self.master:
            mx = self.master.winfo_x()
            my = self.master.winfo_y()
            mw = self.master.winfo_width()
            mh = self.master.winfo_height()
            x = mx + (mw - 500) // 2
            y = my + (mh - 600) // 2
            self.geometry(f"+{x}+{y}")

    # ── Field helpers ────────────────────────────────────────────────────

    def _add_field(
        self,
        parent: ctk.CTkScrollableFrame,
        label: str,
        row: int,
        *,
        required: bool = False,
        number: bool = False,
        default: str = "",
        optional: bool = False,
        readonly: bool = False,
    ) -> ctk.CTkEntry:
        display = label
        if required:
            display = f"{label} *"
        elif optional:
            display = f"{label} (opcional)"

        ctk.CTkLabel(
            parent,
            text=display,
            font=("Segoe UI", 12),
            text_color="#ffffff",
        ).grid(row=row, column=0, padx=(0, 10), pady=6, sticky="w")

        entry = ctk.CTkEntry(
            parent,
            width=FIELD_WIDTH,
            height=36,
            border_color="#444444",
            font=("Segoe UI", 13),
        )
        entry.grid(row=row, column=1, pady=6, sticky="ew")

        if default:
            entry.insert(0, default)

        if readonly:
            entry.configure(state="readonly")

        if number:
            vcmd = parent.register(self._validate_number)
            entry.configure(validate="key", validatecommand=(vcmd, "%P"))

        return entry

    @staticmethod
    def _validate_number(value: str) -> bool:
        if not value:
            return True
        # Allow empty, digits, and one decimal dot
        if value.count(".") > 1:
            return False
        allowed = set("0123456789.")
        return all(c in allowed for c in value)

    def _bind_events(self):
        self._field_nombre.focus()
        self._field_nombre.bind("<Return>", lambda _: self._field_marca.focus())
        self._field_marca.bind("<Return>", lambda _: self._field_precio.focus())
        self._field_precio.bind("<Return>", lambda _: self._field_stock.focus())
        self._field_stock.bind("<Return>", lambda _: self._field_categoria.focus())
        self._field_categoria.bind("<Return>", lambda _: self._field_barcode.focus())
        self._field_barcode.bind("<Return>", lambda _: self._field_unidad.focus())
        self._field_unidad.bind("<Return>", lambda _: self._field_cant_bolsita.focus())
        self._field_cant_bolsita.bind("<Return>", lambda _: self._field_cant_bolson.focus())
        self._field_cant_bolson.bind("<Return>", lambda _: self._on_save())

    def _prefill(self, prod: dict):
        mapping = {
            "_field_nombre": "name",
            "_field_marca": "brand",
            "_field_precio": "price",
            "_field_stock": "stock",
            "_field_categoria": "category",
            "_field_barcode": "barcode",
            "_field_unidad": "unit",
            "_field_cant_bolsita": "cant_bolsita",
            "_field_cant_bolson": "cant_bolson",
            "_field_source": "source",
        }
        for attr, key in mapping.items():
            field = getattr(self, attr, None)
            if field is None:
                continue
            val = prod.get(key)
            if val is None:
                continue
            field.delete(0, "end")
            field.insert(0, str(val))

        # Source stays readonly
        src = self._field_source
        src.configure(state="normal")
        src.delete(0, "end")
        src.insert(0, str(prod.get("source", "manual")))
        src.configure(state="readonly")

    # ── Save logic ───────────────────────────────────────────────────────

    def _on_save(self):
        """Validate fields and start background save."""
        # Required validation
        nombre = self._field_nombre.get().strip()
        if not nombre:
            self._show_error("El campo Nombre es obligatorio.")
            self._field_nombre.focus()
            return

        # Build payload
        data = {
            "name": nombre,
            "brand": self._field_marca.get().strip(),
            "price": self._parse_number(self._field_precio.get()),
            "stock": self._parse_number(self._field_stock.get(), default=0),
            "category": self._field_categoria.get().strip(),
            "barcode": self._field_barcode.get().strip(),
            "unit": self._field_unidad.get().strip() or "UND",
            "cant_bolsita": self._parse_number(
                self._field_cant_bolsita.get(), default=None
            ),
            "cant_bolson": self._parse_number(
                self._field_cant_bolson.get(), default=None
            ),
        }

        self._set_loading(True)
        if self.is_edit:
            pid = self.product.get("id", self.product.get("ID", 0))
            threading.Thread(
                target=self._save_edit_thread, args=(pid, data), daemon=True
            ).start()
        else:
            threading.Thread(
                target=self._save_create_thread, args=(data,), daemon=True
            ).start()

    def _save_create_thread(self, data: dict):
        try:
            self.client.create_product(data)
            self.after(0, self._on_save_success)
        except Exception as e:
            self.after(0, lambda msg=str(e): self._show_error(f"Error al crear: {msg}"))

    def _save_edit_thread(self, pid: int, data: dict):
        try:
            self.client.update_product(pid, data)
            self.after(0, self._on_save_success)
        except Exception as e:
            self.after(0, lambda msg=str(e): self._show_error(f"Error al guardar: {msg}"))

    def _on_save_success(self):
        msg = "Producto actualizado" if self.is_edit else "Producto creado"
        self._show_success(f"✓ {msg} correctamente")
        if self.on_save_callback:
            self.on_save_callback()
        self.after(600, self.destroy)

    # ── Helpers ──────────────────────────────────────────────────────────

    @staticmethod
    def _parse_number(value: str, default: float | None = 0.0) -> float | None:
        cleaned = value.strip().replace(",", ".")
        if not cleaned:
            return default
        try:
            return float(cleaned)
        except ValueError:
            return default

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self.save_btn.configure(state=state, text="⏳ Guardando…" if loading else "Guardar")
        self.cancel_btn.configure(state=state)
        if loading:
            self.status_label.configure(text="⏳ Guardando…", text_color="#8899AA")

    def _show_success(self, msg: str):
        self.status_label.configure(text=msg, text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"✗ {msg}", text_color="#E74C3C")
