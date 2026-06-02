---
name: customtkinter-gui
description: Creación de GUIs desktop con CustomTkinter para Ferre Click. Use cuando necesite crear ventanas, frames, modales, tablas, formularios, o clientes HTTP que consuman APIs REST. Incluye threading seguro y manejo de estados visuales.
---

# customtkinter-gui

Skill para crear GUIs desktop con CustomTkinter que consumen APIs REST.

## Estructura típica de un módulo UI
```
ui/<module>/
  __init__.py
  app.py       # Ventana principal
  frames/      # Frames reutilizables
  modals/      # Diálogos modales
  widgets/     # Widgets personalizados
  client.py    # Cliente httpx para API
  state.py     # Manejo de estado
```

## Patrones comunes

### Cliente HTTP async con httpx
```python
import httpx
from typing import Any

class ApiClient:
    def __init__(self, base_url: str, token: str = ""):
        self.client = httpx.Client(base_url=base_url, timeout=30)
        self.token = token

    def _headers(self) -> dict:
        h = {"Authorization": f"Bearer {self.token}"}
        # h["X-Machine-Fingerprint"] = get_fingerprint()
        return h

    def get(self, path: str) -> Any:
        r = self.client.get(path, headers=self._headers())
        r.raise_for_status()
        return r.json()

    def post(self, path: str, data: dict) -> Any:
        r = self.client.post(path, json=data, headers=self._headers())
        r.raise_for_status()
        return r.json()
```

### Threading seguro para no bloquear UI
```python
import threading
import customtkinter as ctk

def run_async(target, on_done=None, on_error=None):
    def wrapper():
        try:
            result = target()
            if on_done:
                on_done(result)
        except Exception as e:
            if on_error:
                on_error(e)
    thread = threading.Thread(target=wrapper, daemon=True)
    thread.start()
```

### Manejo de estados visuales
```python
def set_loading(btn: ctk.CTkButton, label: ctk.CTkLabel):
    btn.configure(state="disabled", text="⏳ Procesando...")
    label.configure(text="Procesando...", text_color="#8899AA")

def set_success(label: ctk.CTkLabel, msg: str):
    label.configure(text=f"✓ {msg}", text_color="#2ECC71")

def set_error(label: ctk.CTkLabel, msg: str):
    label.configure(text=f"✗ {msg}", text_color="#E74C3C")

def set_idle(btn: ctk.CTkButton, text: str, label: ctk.CTkLabel, msg: str):
    btn.configure(state="normal", text=text)
    label.configure(text=msg, text_color="#8899AA")
```

## Sistema de diseño (obligatorio)
- Modo oscuro: fondo `#1A1D23`, texto `#ffffff`
- Cards/frames: `#2b2b2b`, esquinas 14px
- Botones: Confirmar `#2ECC71`, Cancelar `#E74C3C`, Acción `#1E4D7A`, Peligro `#B03A2E`, Neutro `#4D4D4D`
- Tablas: header `#333333`, filas `#1e1e1e`/`#252525`, egresos `#ff6666`
- Acotes por módulo: Azul POS, Verde Cotizador, Morado Nota, Ámbar PDFs, Marrón Barra

## Agentes que usan esta skill
- customtkinter
- backend

## Referencias
- Diseño visual completo: `inicio/plans/02-guis-actuales.md`
