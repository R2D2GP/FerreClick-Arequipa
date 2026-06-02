from __future__ import annotations

from datetime import date
from typing import Any

from fpdf import FPDF

_PAYMENT_DISPLAY: dict[str, str] = {
    "efectivo": "Efectivo",
    "yape_eximp": "Yape 'Eximp'",
    "bcp_eximp": "BCP 'Eximp'",
    "yape_fredy": "Yape 'Fredy'",
    "bcp_fredy": "BCP 'Fredy'",
    "yape_reyna": "Yape 'Reyna'",
    "yape_andrea": "Yape 'Andrea'",
    "flete_1": "Flete 1",
    "flete_2": "Flete 2",
    "flete_3": "Flete 3",
    "factura_1": "Factura 1",
    "factura_2": "Factura 2",
    "factura_3": "Factura 3",
    "almuerzo": "Almuerzo",
    "viaticos": "Viaticos",
    "devolucion": "Devolucion",
    "prestamo": "Prestamo",
    "recarga": "Recarga",
    "deuda_pendiente": "Deuda Pendiente",
    "servicio": "Servicio",
}

_NON_CASH_METHODS: set[str] = {
    "yape_eximp", "bcp_eximp", "yape_fredy", "bcp_fredy",
    "yape_reyna", "yape_andrea",
}

_INCOME_METHODS: set[str] = {
    "efectivo", "yape_eximp", "bcp_eximp", "yape_fredy",
    "bcp_fredy", "yape_reyna", "yape_andrea",
}

_EXPENSE_METHODS: set[str] = {
    "flete_1", "flete_2", "flete_3", "factura_1", "factura_2",
    "factura_3", "almuerzo", "viaticos", "devolucion",
    "prestamo", "recarga", "deuda_pendiente", "servicio",
}

_PAGE_W = 210
_COL_W = 190


def _disp_method(m: str) -> str:
    return _PAYMENT_DISPLAY.get(m, m)


def _format_date(d: Any) -> str:
    if isinstance(d, date):
        return d.strftime("%d-%m-%Y")
    parts = str(d).split("-")
    if len(parts) == 3:
        return f"{parts[2]}-{parts[1]}-{parts[0]}"
    return str(d)


def _aggregate_payments(items: list[dict]) -> dict[str, float]:
    agg: dict[str, float] = {}
    for mov in items:
        for p in mov.get("payments", []):
            method = p.get("method", "")
            amount = float(p.get("amount", 0) or 0)
            agg[method] = agg.get(method, 0) + amount
    return agg


def _map_payments_to_columns(
    payments: list[dict], is_expense: bool
) -> dict[int, dict | None]:
    cols: dict[int, dict | None] = {2: None, 3: None, 4: None}
    if is_expense:
        for i, p in enumerate(payments):
            if i < 3:
                cols[2 + i] = p
    else:
        efectivo = None
        yape = []
        bcp = []
        for p in payments:
            m = p.get("method", "")
            if m == "efectivo":
                efectivo = p
            elif m.startswith("yape_"):
                yape.append(p)
            elif m.startswith("bcp_"):
                bcp.append(p)
            else:
                yape.append(p)
        cols[2] = efectivo
        if yape:
            cols[3] = yape[0]
        if bcp:
            cols[4] = bcp[0]
        elif len(yape) > 1:
            cols[4] = yape[1]
    return cols


class PDFReportGenerator:
    def __init__(self, date_from: date, date_to: date, items: list[dict]):
        self.date_from = date_from
        self.date_to = date_to
        self.items = items
        self.pdf = FPDF(orientation="P", unit="mm", format="A4")
        self.pdf.set_auto_page_break(auto=True, margin=15)
        self._build()

    def _build(self):
        self.pdf.add_page()
        self._draw_table()
        self._draw_summary_table()

    def _draw_table(self):
        pdf = self.pdf

        cols = ["Concepto", "Pago 1", "Pago 2", "Pago 3", "Total"]
        col_widths = [35, 36, 36, 36, 47]

        pdf.set_font("Courier", "B", 7)
        for i, col in enumerate(cols):
            pdf.cell(col_widths[i], 6, col, border=1, fill=False, align="C")
        pdf.ln()

        pdf.set_font("Courier", "", 7)
        pdf.set_text_color(0, 0, 0)

        for mov in self.items:
            mov_type = mov.get("type", "")
            is_expense = mov_type == "expense"

            concept = mov.get("concept", "")
            if len(concept) > 18:
                concept = concept[:15] + "..."

            payments = mov.get("payments", [])
            col_map = _map_payments_to_columns(payments, is_expense)

            total = float(mov.get("total", 0) or 0)
            row_h = 5

            pdf.cell(col_widths[0], row_h, concept, border=1, fill=False, align="L")

            for i in range(3):
                p = col_map.get(2 + i)
                if p:
                    amt_val = float(p.get("amount", 0) or 0)
                    amt_str = f"{amt_val:.2f}" if not is_expense else f"-{abs(amt_val):.2f}"
                    method = p.get("method", "")
                    disp = _disp_method(method)
                    if len(disp) > 10:
                        disp = disp[:9] + "."
                    cell_text = f"{amt_str} {disp}"
                else:
                    cell_text = ""
                pdf.cell(col_widths[1 + i], row_h, cell_text, border=1, fill=False, align="C")

            total_str = f"S/{total:.2f}" if not is_expense else f"-S/{abs(total):.2f}"
            pdf.cell(col_widths[4], row_h, total_str, border=1, fill=False, align="R")
            pdf.ln()

        pdf.ln(6)

    def _draw_summary_table(self):
        pdf = self.pdf
        income_items = [m for m in self.items if m.get("type") == "income"]
        expense_items = [m for m in self.items if m.get("type") == "expense"]

        total_income = sum(float(m.get("total", 0) or 0) for m in income_items)
        total_expense = sum(float(m.get("total", 0) or 0) for m in expense_items)

        income_by_method = _aggregate_payments(income_items)
        expense_by_method = _aggregate_payments(expense_items)
        non_cash_amount = sum(
            income_by_method.get(m, 0) for m in _NON_CASH_METHODS
        )

        # Collect rows: (label, amount, is_bold)
        rows: list[tuple[str, float, bool]] = []
        rows.append(("Total Ingresos", total_income, True))

        for method in sorted(_NON_CASH_METHODS):
            amt = income_by_method.get(method, 0)
            if amt > 0:
                rows.append((f"(-) {_disp_method(method)}", -amt, False))

        rows.append(("(-) Total Egresos", -total_expense, True))
        cash_final = total_income - non_cash_amount - total_expense
        rows.append(("Total Efectivo a entregar", cash_final, True))

        # Draw 2-column table
        label_w = 130
        amount_w = 60

        pdf.set_font("Courier", "B", 9)
        pdf.cell(label_w, 6, "Resumen", border=1, fill=False, align="C")
        pdf.cell(amount_w, 6, "Monto", border=1, fill=False, align="C")
        pdf.ln()

        for label, amount, is_bold in rows:
            if is_bold:
                pdf.set_font("Courier", "B", 9)
            else:
                pdf.set_font("Courier", "", 9)

            amount_str = f"S/ {amount:+.2f}"
            pdf.cell(label_w, 6, label, border=1, fill=False, align="L")
            pdf.cell(amount_w, 6, amount_str, border=1, fill=False, align="R")
            pdf.ln()

    def get_bytes(self) -> bytes:
        return bytes(self.pdf.output())


def generate_report_pdf(date_from: date, date_to: date, items: list[dict]) -> bytes:
    gen = PDFReportGenerator(date_from, date_to, items)
    return gen.get_bytes()
