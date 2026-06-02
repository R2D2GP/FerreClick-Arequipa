from __future__ import annotations

import calendar
from collections.abc import Callable
from datetime import date

import customtkinter as ctk


class DatePicker(ctk.CTkToplevel):
    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        callback: Callable[[str], None],
        initial: str | None = None,
    ):
        super().__init__(parent)
        self.callback = callback
        self.selected: date | None = parse_dmy(initial) if initial else None

        self._current_year = self.selected.year if self.selected else date.today().year
        self._current_month = self.selected.month if self.selected else date.today().month

        self.title("Seleccionar Fecha")
        self.geometry("360x360")
        self.resizable(False, False)
        self.grab_set()
        self.transient(parent)

        self.configure(fg_color="#1A1D23")

        self._build_ui()
        self._render()

    def _build_ui(self):
        # ── Navigation bar ──
        nav = ctk.CTkFrame(self, fg_color="#2b2b2b", corner_radius=10)
        nav.pack(fill="x", padx=12, pady=(12, 4))

        self._prev_btn = ctk.CTkButton(
            nav, text="◀", width=36, height=30,
            fg_color="#4D4D4D", hover_color="#666666",
            font=("Segoe UI", 13), command=self._prev_month,
        )
        self._prev_btn.pack(side="left", padx=8, pady=6)

        self._month_label = ctk.CTkLabel(
            nav,
            text="",
            font=("Segoe UI", 14, "bold"),
            text_color="#ffffff",
        )
        self._month_label.pack(side="left", fill="x", expand=True)

        self._next_btn = ctk.CTkButton(
            nav, text="▶", width=36, height=30,
            fg_color="#4D4D4D", hover_color="#666666",
            font=("Segoe UI", 13), command=self._next_month,
        )
        self._next_btn.pack(side="right", padx=8, pady=6)

        # ── Day grid ──
        grid_frame = ctk.CTkFrame(self, fg_color="#2b2b2b", corner_radius=10)
        grid_frame.pack(fill="both", expand=True, padx=12, pady=(4, 4))

        self._day_buttons: list[ctk.CTkButton] = []

        # Weekday headers
        for col, day_name in enumerate(["Lu", "Ma", "Mi", "Ju", "Vi", "Sa", "Do"]):
            ctk.CTkLabel(
                grid_frame,
                text=day_name,
                font=("Segoe UI", 11, "bold"),
                text_color="#8899AA",
                width=42, height=28,
                anchor="center",
            ).grid(row=0, column=col, padx=1, pady=(6, 2))

        # Day cells (6 rows x 7 cols = 42 cells)
        for row in range(6):
            for col in range(7):
                btn = ctk.CTkButton(
                    grid_frame,
                    text="",
                    width=42, height=34,
                    corner_radius=6,
                    fg_color="transparent",
                    hover_color="#1E4D7A",
                    text_color="#ffffff",
                    font=("Segoe UI", 12),
                    command=lambda r=row, c=col: self._on_day_click(r, c),
                )
                btn.grid(row=row + 1, column=col, padx=1, pady=1)
                self._day_buttons.append(btn)

        # ── Bottom buttons ──
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=12, pady=(2, 12))

        ctk.CTkButton(
            bottom, text="Hoy", width=80, height=32,
            fg_color="#1E4D7A", hover_color="#2A6BAA",
            font=("Segoe UI", 12), command=self._go_today,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            bottom, text="Cancelar", width=80, height=32,
            fg_color="#4D4D4D", hover_color="#666666",
            font=("Segoe UI", 12), command=self.destroy,
        ).pack(side="right")

    def _render(self):
        cal = calendar.monthcalendar(self._current_year, self._current_month)
        month_name = calendar.month_name[self._current_month]
        self._month_label.configure(
            text=f"{month_name} {self._current_year}"
        )

        today = date.today()

        # Clear all buttons
        for btn in self._day_buttons:
            btn.configure(text="", fg_color="transparent", state="disabled")

        for row_idx, week in enumerate(cal):
            for col_idx, day in enumerate(week):
                if day == 0:
                    continue
                btn_idx = row_idx * 7 + col_idx
                btn = self._day_buttons[btn_idx]
                btn.configure(text=str(day), state="normal")

                cell_date = date(self._current_year, self._current_month, day)

                if self.selected and cell_date == self.selected:
                    btn.configure(fg_color="#1E4D7A")
                elif cell_date == today:
                    btn.configure(fg_color="#2ECC71")
                else:
                    btn.configure(fg_color="transparent")

    def _prev_month(self):
        if self._current_month == 1:
            self._current_month = 12
            self._current_year -= 1
        else:
            self._current_month -= 1
        self._render()

    def _next_month(self):
        if self._current_month == 12:
            self._current_month = 1
            self._current_year += 1
        else:
            self._current_month += 1
        self._render()

    def _on_day_click(self, row: int, col: int):
        btn_idx = row * 7 + col
        btn = self._day_buttons[btn_idx]
        day_str = btn.cget("text")
        if not day_str:
            return
        day = int(day_str)
        self.selected = date(self._current_year, self._current_month, day)
        self._render()
        result = self.selected.strftime("%d-%m-%Y")
        self.callback(result)
        self.after(150, self.destroy)

    def _go_today(self):
        today = date.today()
        self._current_year = today.year
        self._current_month = today.month
        self.selected = today
        self._render()
        result = today.strftime("%d-%m-%Y")
        self.callback(result)
        self.after(150, self.destroy)


def parse_dmy(dmy: str) -> date | None:
    try:
        parts = dmy.strip().split("-")
        if len(parts) == 3:
            return date(int(parts[2]), int(parts[1]), int(parts[0]))
        return None
    except (ValueError, IndexError):
        return None
