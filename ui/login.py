from __future__ import annotations

import threading
from collections.abc import Callable

import customtkinter as ctk
import httpx

from ui.client import ApiClient


class LoginFrame(ctk.CTkFrame):
    def __init__(
        self,
        parent: ctk.CTkFrame,
        client: ApiClient,
        on_success: Callable[[dict], None],
    ):
        super().__init__(parent)
        self.client = client
        self.on_success = on_success
        self._setup_ui()

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        frame = ctk.CTkFrame(self, corner_radius=14)
        frame.grid(row=0, column=0, padx=30, pady=30, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame, text="Ferre Click", font=("Segoe UI", 24, "bold"), text_color="#ffffff"
        ).grid(row=0, column=0, pady=(30, 5))

        ctk.CTkLabel(
            frame, text="Sistema de Gestión", font=("Segoe UI", 14), text_color="#8899AA"
        ).grid(row=1, column=0, pady=(0, 30))

        ctk.CTkLabel(frame, text="Usuario", font=("Segoe UI", 12)).grid(
            row=2, column=0, pady=(0, 5), padx=30, sticky="w"
        )
        self.username_entry = ctk.CTkEntry(frame, height=40)
        self.username_entry.grid(row=3, column=0, pady=(0, 15), padx=30, sticky="ew")

        ctk.CTkLabel(frame, text="Contraseña", font=("Segoe UI", 12)).grid(
            row=4, column=0, pady=(0, 5), padx=30, sticky="w"
        )
        self.password_entry = ctk.CTkEntry(frame, show="*", height=40)
        self.password_entry.grid(row=5, column=0, pady=(0, 25), padx=30, sticky="ew")

        self.login_btn = ctk.CTkButton(
            frame,
            text="Ingresar",
            command=self._on_login,
            fg_color="#1E4D7A",
            hover_color="#2A6BAA",
            height=44,
            font=("Segoe UI", 14, "bold"),
        )
        self.login_btn.grid(row=6, column=0, pady=(0, 10), padx=30, sticky="ew")

        self.status_label = ctk.CTkLabel(
            frame, text="", font=("Segoe UI", 12), text_color="#8899AA"
        )
        self.status_label.grid(row=7, column=0, pady=(0, 20))

        self.username_entry.focus()
        self.password_entry.bind("<Return>", lambda e: self._on_login())

    def _on_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            self._show_error("Ingrese usuario y contraseña")
            return

        self._set_loading(True)
        threading.Thread(target=self._do_login, args=(username, password), daemon=True).start()

    def _do_login(self, username: str, password: str):
        try:
            result = self.client.login(username, password)
            self.after(0, lambda: self.on_success(result))
        except httpx.HTTPStatusError as e:
            sc = e.response.status_code
            if sc == 401:
                self.after(0, lambda: self._show_error("Credenciales inválidas"))
            elif sc == 429:
                self.after(0, lambda: self._show_error("Demasiados intentos. Espere un minuto."))
            else:
                self.after(0, lambda s=sc: self._show_error(f"Error del servidor ({s})"))
        except httpx.ConnectError:
            self.after(0, lambda: self._show_error("Error de conexión"))
        except Exception:
            self.after(0, lambda: self._show_error("Error inesperado"))

    def _set_loading(self, loading: bool):
        if loading:
            self.login_btn.configure(state="disabled", text="⏳ Ingresando...")
            self.status_label.configure(text="Conectando...", text_color="#8899AA")
        else:
            self.login_btn.configure(state="normal", text="Ingresar")
            self.status_label.configure(text="", text_color="#8899AA")

    def _show_error(self, msg: str):
        self._set_loading(False)
        self.status_label.configure(text=f"✗ {msg}", text_color="#E74C3C")
