import ctypes
import os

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

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Ferre Click — Sistema de Gestión")
        self.geometry("1280x820")
        self.resizable(False, False)
        self.iconbitmap("image.ico")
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
