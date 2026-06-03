from __future__ import annotations

import threading

import customtkinter as ctk

from ui.client import ApiClient
from ui.product_form import ProductForm

PAGE_SIZE = 20

COLUMNS = [
    ("Nombre", 1, 200),
    ("Precio", 0, 100),
    ("Código Barra", 0, 150),
    ("Acciones", 0, 170),
]


class CatalogFrame(ctk.CTkFrame):
    ACCENT = "#1E4D7A"

    def __init__(self, parent: ctk.CTkFrame, client: ApiClient, app):
        super().__init__(parent)
        self.client = client
        self.app = app
        self.products: list[dict] = []
        self.current_page = 1
        self.total_count = 0
        self.search_query = ""
        self._row_widgets: list[dict] = []
        self._setup_ui()
        self._load_products()

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._create_top_bar()
        self._create_table()
        self._create_pagination()
        self._create_status_label()

    def _create_top_bar(self):
        bar = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        bar.grid(row=0, column=0, padx=20, pady=(20, 8), sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        back_btn = ctk.CTkButton(
            bar,
            text="← Volver",
            command=self._on_back,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=100,
            height=36,
            font=("Segoe UI", 13),
        )
        back_btn.grid(row=0, column=0, padx=(12, 4), pady=12)

        ctk.CTkLabel(
            bar, text="🔍", font=("Segoe UI", 16), text_color="#ffffff"
        ).grid(row=0, column=1, padx=(4, 4), pady=12)

        self.search_entry = ctk.CTkEntry(
            bar, height=36, placeholder_text="Buscar por nombre, marca o código…"
        )
        self.search_entry.grid(row=0, column=2, padx=4, pady=12, sticky="ew")
        bar.grid_columnconfigure(2, weight=1)
        self.search_entry.bind("<Return>", lambda _: self._on_search())

        self.search_btn = ctk.CTkButton(
            bar,
            text="Buscar",
            command=self._on_search,
            fg_color="#4D4D4D",
            hover_color="#666666",
            height=36,
            font=("Segoe UI", 13),
        )
        self.search_btn.grid(row=0, column=3, padx=4, pady=12)

        self.new_btn = ctk.CTkButton(
            bar,
            text="+ Nuevo Producto",
            command=self._on_new_product,
            fg_color="#1E4D7A",
            hover_color="#2A6BAA",
            height=36,
            font=("Segoe UI", 13, "bold"),
        )
        self.new_btn.grid(row=0, column=4, padx=(4, 16), pady=12)

    def _create_table(self):
        table_frame = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        table_frame.grid(row=2, column=0, padx=20, pady=(4, 8), sticky="nsew")
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(table_frame, fg_color="#333333", corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        for col_idx, (label, weight, minsize) in enumerate(COLUMNS):
            header.grid_columnconfigure(col_idx, weight=weight, minsize=minsize)
            ctk.CTkLabel(
                header,
                text=label,
                font=("Segoe UI", 12, "bold"),
                text_color="#ffffff",
                fg_color="#333333",
                padx=6,
                pady=8,
            ).grid(row=0, column=col_idx, padx=(10, 2), pady=8, sticky="w")

        self.rows_container = ctk.CTkScrollableFrame(
            table_frame, fg_color="transparent", corner_radius=0
        )
        self.rows_container.grid(row=1, column=0, sticky="nsew", pady=(1, 0))
        for col_idx, (_, weight, minsize) in enumerate(COLUMNS):
            self.rows_container.grid_columnconfigure(col_idx, weight=weight, minsize=minsize)

    def _create_pagination(self):
        pag_frame = ctk.CTkFrame(self, corner_radius=14, fg_color="#2b2b2b")
        pag_frame.grid(row=3, column=0, padx=20, pady=(0, 4), sticky="ew")
        pag_frame.grid_columnconfigure(1, weight=1)

        self.prev_btn = ctk.CTkButton(
            pag_frame,
            text="◀ Anterior",
            command=self._on_prev_page,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=110,
            height=34,
            font=("Segoe UI", 13),
        )
        self.prev_btn.grid(row=0, column=0, padx=12, pady=10)

        self.page_label = ctk.CTkLabel(
            pag_frame,
            text="Página 1 de 1",
            font=("Segoe UI", 13),
            text_color="#ffffff",
        )
        self.page_label.grid(row=0, column=1, padx=10, pady=10)

        self.next_btn = ctk.CTkButton(
            pag_frame,
            text="Siguiente ▶",
            command=self._on_next_page,
            fg_color="#4D4D4D",
            hover_color="#666666",
            width=110,
            height=34,
            font=("Segoe UI", 13),
        )
        self.next_btn.grid(row=0, column=2, padx=12, pady=10)

    def _create_status_label(self):
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 12),
            text_color="#8899AA",
        )
        self.status_label.grid(row=4, column=0, pady=(0, 14))

    def _load_products(self):
        self._set_loading(True)
        threading.Thread(target=self._fetch_products, daemon=True).start()

    def _fetch_products(self):
        try:
            skip = (self.current_page - 1) * PAGE_SIZE
            if self.search_query:
                result = self.client.search_products(
                    self.search_query, skip=skip, limit=PAGE_SIZE
                )
            else:
                result = self.client.get_products(skip=skip, limit=PAGE_SIZE)

            products = result.get("items", result.get("data", []))
            total = result.get("total", result.get("count", len(products)))

            self.after(0, lambda: self._render_products(products, total))
        except Exception as e:
            self.after(0, lambda msg=str(e): self._show_error(f"Error al cargar productos: {msg}"))

    def _render_products(self, products: list[dict], total: int):
        self.products = products
        self.total_count = total

        for row in self._row_widgets:
            for w in row.values():
                w.destroy()
        self._row_widgets.clear()

        if not products:
            self._show_empty_state()
            self._update_pagination()
            self._set_loading(False)
            return

        for idx, prod in enumerate(products):
            self._create_product_row(idx, prod)

        self._update_pagination()
        self.status_label.configure(
            text=f"✓ {total} producto(s) encontrado(s)",
            text_color="#4CAF50",
        )
        self._set_loading(False)

    def _get_nombre_max_chars(self) -> int:
        col_width = self.rows_container.winfo_width()
        # Nombre column gets ~40-50% of space; avg char ~7px
        estimated = max(15, int((col_width * 0.45) / 7))
        return min(estimated, 80)

    def _create_product_row(self, idx: int, prod: dict):
        bg = "#1e1e1e" if idx % 2 == 0 else "#252525"
        row_frame = ctk.CTkFrame(
            self.rows_container, fg_color=bg, corner_radius=0, height=38
        )
        row_frame.grid(row=idx, column=0, columnspan=len(COLUMNS), sticky="ew", pady=0)
        for col_idx, (_, weight, minsize) in enumerate(COLUMNS):
            row_frame.grid_columnconfigure(col_idx, weight=weight, minsize=minsize)

        name = prod.get("name", "")
        max_chars = self._get_nombre_max_chars()
        nombre = name[:max_chars] + "..." if len(name) > max_chars else name

        values = [
            nombre,
            f"S/ {prod.get('price', 0):.2f}",
            prod.get("barcode", ""),
        ]

        for col_idx, val in enumerate(values):
            ctk.CTkLabel(
                row_frame,
                text=val,
                font=("Segoe UI", 12),
                text_color="#ffffff",
                fg_color=bg,
                padx=6,
                pady=4,
                anchor="w",
            ).grid(row=0, column=col_idx, padx=(10, 2), pady=4, sticky="w")

        actions_frame = ctk.CTkFrame(row_frame, fg_color=bg, corner_radius=0)
        actions_frame.grid(row=0, column=len(values), padx=(10, 2), pady=4, sticky="w")
        actions_frame.grid_columnconfigure((0, 1), weight=1)

        prod_id = prod.get("id", prod.get("ID", 0))

        ctk.CTkButton(
            actions_frame,
            text="Editar",
            command=lambda pid=prod_id: self._on_edit_product(pid),
            fg_color="#1E4D7A",
            hover_color="#2A6BAA",
            width=60,
            height=28,
            font=("Segoe UI", 11),
        ).grid(row=0, column=0, padx=(0, 3))

        del_btn = ctk.CTkButton(
            actions_frame,
            text="Eliminar",
            command=lambda pid=prod_id: self._on_delete_product(pid),
            fg_color="#B03A2E",
            hover_color="#7B241C",
            width=65,
            height=28,
            font=("Segoe UI", 11),
        )
        del_btn.grid(row=0, column=1, padx=(3, 0))

        self._row_widgets.append({"frame": row_frame, "delete": del_btn})

    def _show_empty_state(self):
        row_frame = ctk.CTkFrame(
            self.rows_container, fg_color="#1e1e1e", corner_radius=0, height=120
        )
        row_frame.grid(row=0, column=0, columnspan=len(COLUMNS), sticky="ew", pady=0)
        row_frame.grid_columnconfigure(0, weight=1)

        msg = "No se encontraron productos."
        if self.search_query:
            msg = f'No se encontraron resultados para "{self.search_query}".'
        ctk.CTkLabel(
            row_frame,
            text=msg,
            font=("Segoe UI", 14),
            text_color="#8899AA",
        ).grid(row=0, column=0, padx=20, pady=40)
        self._row_widgets.append({"frame": row_frame})

    def _update_pagination(self):
        total_pages = max(1, (self.total_count + PAGE_SIZE - 1) // PAGE_SIZE)
        self.page_label.configure(text=f"Página {self.current_page} de {total_pages}")
        self.prev_btn.configure(state="disabled" if self.current_page <= 1 else "normal")
        self.next_btn.configure(state="disabled" if self.current_page >= total_pages else "normal")

    def _on_prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self._load_products()

    def _on_next_page(self):
        total_pages = max(1, (self.total_count + PAGE_SIZE - 1) // PAGE_SIZE)
        if self.current_page < total_pages:
            self.current_page += 1
            self._load_products()

    def _on_search(self):
        query = self.search_entry.get().strip()
        self.search_query = query
        self.current_page = 1
        self._load_products()

    def _on_new_product(self):
        ProductForm(self.client, on_save_callback=self._on_form_saved)

    def _on_edit_product(self, product_id: int):
        prod = next((p for p in self.products if p.get("id") == product_id), None)
        if prod:
            ProductForm(
                self.client,
                product=prod,
                on_save_callback=self._on_form_saved,
            )

    def _on_delete_product(self, product_id: int):
        confirm = ctk.CTkToplevel(self)
        confirm.title("Confirmar eliminación")
        confirm.geometry("380x180")
        confirm.resizable(False, False)
        confirm.grab_set()
        confirm.transient(self)

        confirm.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            confirm,
            text="¿Está seguro de eliminar este producto?",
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
            t = threading.Thread(
                target=self._delete_product_thread, args=(product_id,), daemon=True
            )
            t.start()

        ctk.CTkButton(
            btn_frame, text="Eliminar",
            fg_color="#B03A2E", hover_color="#7B241C",
            command=_do_delete, width=100, font=("Segoe UI", 13),
        ).grid(row=0, column=0, padx=8)

        ctk.CTkButton(
            btn_frame, text="Cancelar",
            fg_color="#4D4D4D", hover_color="#666666",
            command=confirm.destroy, width=100, font=("Segoe UI", 13),
        ).grid(row=0, column=1, padx=8)

    def _delete_product_thread(self, product_id: int):
        try:
            self.client.delete_product(product_id)
            self.after(0, self._on_delete_success)
        except Exception as e:
            self.after(0, lambda msg=str(e): self._show_error(f"Error al eliminar: {msg}"))

    def _on_delete_success(self):
        self._show_success("Producto eliminado correctamente")
        self._load_products()

    def _on_form_saved(self):
        self._load_products()

    def _on_back(self):
        self.app.show_dashboard()

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self.search_btn.configure(state=state)
        self.new_btn.configure(state=state)
        self.prev_btn.configure(state=state)
        self.next_btn.configure(state=state)
        if loading:
            self.status_label.configure(text="⏳ Cargando…", text_color="#8899AA")
        else:
            self.status_label.configure(text="", text_color="#8899AA")

    def _show_success(self, msg: str):
        self.status_label.configure(text=f"✓ {msg}", text_color="#4CAF50")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"✗ {msg}", text_color="#E74C3C")
