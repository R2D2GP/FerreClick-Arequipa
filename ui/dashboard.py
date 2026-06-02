from __future__ import annotations

import customtkinter as ctk

from ui.client import ApiClient

MODULES = [
    {"name": "Caja Tienda", "icon": "📟", "color": "#1E4D7A",
     "description": "Punto de venta — Ingresos y Egresos"},
    {"name": "Notas de entrega", "icon": "📦", "color": "#1A6B4A",
     "description": "Notas de entrega - productos IPS"},
    {"name": "Catálogo", "icon": "📋", "color": "#6B2F7A",
     "description": "Gestión de productos y búsqueda"},
    {"name": "Lector PDFs", "icon": "📄", "color": "#6B5A1A",
     "description": "Procesa notas PDF a Excel"},
    {"name": "Código de Barra", "icon": "🏷️", "color": "#A0522D",
     "description": "Facturas PDF a códigos de barra"},
    {"name": "Clientes", "icon": "👥", "color": "#2E86C1",
     "description": "Gestión de clientes — lista, búsqueda, importar"},
]

ACTION_MAP = {
    "Caja Tienda": "show_pos",
    "Notas de entrega": "show_quoting",
    "Catálogo": "show_catalog",
    "Lector PDFs": "show_pdf_reader",
    "Código de Barra": "show_barcode",
    "Clientes": "show_clients",
}


class DashboardFrame(ctk.CTkFrame):
    def __init__(
        self,
        parent: ctk.CTkFrame,
        client: ApiClient,
        login_result: dict,
        app,
    ):
        super().__init__(parent)
        self.client = client
        self.app = app
        self.user = login_result.get("user", {})
        self._setup_ui()

    def _setup_ui(self):
        ctk.CTkLabel(
            self, text="SISTEMA DE GESTION", font=("Segoe UI", 22, "bold"), text_color="#ffffff"
        ).pack(pady=(30, 2))

        ctk.CTkLabel(
            self, text="FERRETERIA", font=("Segoe UI", 14), text_color="#8899AA"
        ).pack(pady=(0, 18))

        for mod in MODULES:
            self._create_card(mod)

        ctk.CTkButton(
            self,
            text="SALIR",
            command=self._on_exit,
            fg_color="#B03A2E",
            hover_color="#7B241C",
            height=36,
            font=("Segoe UI", 13, "bold"),
            width=200,
        ).pack(pady=(12, 8))

        self.status_label = ctk.CTkLabel(
            self, text="Sesion iniciada", font=("Segoe UI", 11), text_color="#4CAF50"
        )
        self.status_label.pack(pady=(0, 10))

    def _create_card(self, mod: dict):
        frame = ctk.CTkFrame(
            self, corner_radius=12, fg_color="#2b2b2b",
            border_width=1.5, border_color=mod["color"],
        )
        frame.pack(fill="x", padx=50, pady=6)

        border = ctk.CTkFrame(frame, width=4, height=72, fg_color=mod["color"], corner_radius=0)
        border.pack(side="left", padx=(0, 10), pady=16)

        text_frame = ctk.CTkFrame(frame, fg_color="transparent")
        text_frame.pack(side="left", fill="x", expand=True, pady=20)

        ctk.CTkLabel(
            text_frame, text=f"{mod['icon']}  {mod['name']}",
            font=("Segoe UI", 18, "bold"), text_color="#ffffff",
        ).pack(anchor="w")

        ctk.CTkLabel(
            text_frame, text=mod["description"], font=("Segoe UI", 13), text_color="#8899AA"
        ).pack(anchor="w")

        btn = ctk.CTkButton(
            frame,
            text="▶",
            width=30,
            height=30,
            corner_radius=15,
            fg_color=mod["color"],
            hover_color=mod["color"],
            font=("Segoe UI", 14),
        )
        btn.pack(side="right", padx=(0, 10))

        frame.bind("<Button-1>", lambda e, m=mod: self._on_module_click(m))
        for child in frame.winfo_children():
            child.bind("<Button-1>", lambda e, m=mod: self._on_module_click(m))
            for subchild in child.winfo_children():
                subchild.bind("<Button-1>", lambda e, m=mod: self._on_module_click(m))

    def _on_module_click(self, mod: dict):
        action = ACTION_MAP.get(mod["name"])
        if action:
            getattr(self.app, action)()
        else:
            self.status_label.configure(
                text=f"{mod['name']} — Proximamente",
                text_color="#8899AA",
            )

    def _on_exit(self):
        self.client.close()
        self.app.quit()
        self.app.destroy()
