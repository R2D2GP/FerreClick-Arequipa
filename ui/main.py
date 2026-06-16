import ctypes
import os
import sys
import tkinter as tk

import customtkinter as ctk

from ui.client import ApiClient
from ui.dashboard import DashboardFrame
from ui.login import LoginFrame

if os.name == "nt":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "ferreclick.sistema.1"
        )
    except Exception:
        pass

def _resource_path(relative: str) -> str:
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative)


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

SPLASH_TEXT = (
    "Ferre Click Arequipa v1.0\n\n"
    "Creado por Arturo Apaza\n\n"
    "\u00a9 2026. Todos los derechos reservados."
)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self._show_splash_ui()
        self.after(2500, self._init_main_ui)

    def _show_splash_ui(self):
        self.overrideredirect(True)
        w, h = 480, 260
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self.lift()
        self.attributes("-topmost", True)

        tk.Label(
            self,
            text=SPLASH_TEXT,
            font=("Segoe UI", 18),
            fg="#ffffff",
            bg="#1A1D23",
            justify="center",
        ).pack(expand=True, fill="both")

        tk.Label(
            self,
            text="Cargando sistema...",
            font=("Segoe UI", 10),
            fg="#667788",
            bg="#1A1D23",
        ).pack(pady=(0, 20))

        self.update()

    def _init_main_ui(self):
        for w in self.winfo_children():
            w.destroy()
        self.withdraw()
        self.overrideredirect(False)
        self.title("Ferre Click — Sistema de Gestión")
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = min(1280, int(sw * 0.92))
        h = min(820, int(sh * 0.88))
        self.geometry(f"{w}x{h}")
        self.resizable(False, False)
        self.iconbitmap(_resource_path("image.ico"))
        self.deiconify()
        self.client = ApiClient()
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True)
        self.show_login()

    def show_login(self):
        self._clear()
        LoginFrame(self.container, self.client, self._on_login_success
                   ).pack(fill="both", expand=True)

    def _on_login_success(self, result):
        self._clear()
        DashboardFrame(self.container, self.client, result, self).pack(fill="both", expand=True)

    def show_dashboard(self):
        self._clear()
        DashboardFrame(self.container, self.client, {"user": {}}, self
                       ).pack(fill="both", expand=True)

    def show_catalog(self):
        self._clear()
        from ui.catalog_window import CatalogFrame
        CatalogFrame(self.container, self.client, self).pack(fill="both", expand=True)

    def show_pos(self):
        self._clear()
        from ui.pos_window import POSFrame
        POSFrame(self.container, self.client, self).pack(fill="both", expand=True)

    def show_pos_report(self):
        self._clear()
        from ui.pos_report import ReportFrame
        ReportFrame(self.container, self.client, self).pack(fill="both", expand=True)

    def show_quoting(self):
        self._clear()
        from ui.quoting_frame import QuotingFrame
        QuotingFrame(self.container, self.client, self).pack(fill="both", expand=True)

    def show_quoting_result(self, quote: dict):
        self._clear()
        from ui.quoting_result import QuotingResultFrame
        QuotingResultFrame(self.container, self.client, self, quote).pack(
            fill="both", expand=True
        )

    def show_pdf_reader(self):
        self._clear()
        from ui.pdf_reader import PDFReaderFrame
        PDFReaderFrame(self.container, self.client, self).pack(fill="both", expand=True)

    def show_barcode(self):
        self._clear()
        from ui.barcode import BarcodeFrame
        BarcodeFrame(self.container, self.client, self).pack(fill="both", expand=True)

    def show_clients(self):
        self._clear()
        from ui.clients_frame import ClientsFrame
        ClientsFrame(self.container, self.client, self).pack(fill="both", expand=True)

    def _clear(self):
        for w in self.container.winfo_children():
            w.destroy()


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
