import os
from io import BytesIO

from openpyxl import load_workbook

TEMPLATE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "templates",
    "Nota-de-entrega-DIFERCOP.xlsx",
)


class ExcelExporter:
    def __init__(self, template_path: str = TEMPLATE_PATH):
        self.template_path = template_path

    def export(self, items: list[dict], metadata: dict | None = None) -> bytes:
        wb = load_workbook(self.template_path)
        wb.properties.creator = "Arturo Apaza"
        wb.properties.category = "Ferre Click Arequipa v1.0 \u2014 \u00a9 2026"
        ws = wb.active

        self._write_header(ws, metadata)
        self._write_items(ws, items)

        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf.getvalue()

    def _write_header(self, ws, metadata: dict | None):
        if not metadata:
            return
        if "cliente" in metadata:
            ws["D7"] = metadata["cliente"]
        if "fecha" in metadata:
            ws["M6"] = metadata["fecha"]
        if "vendedor" in metadata:
            ws["E6"] = metadata["vendedor"]
        if "cond_pago" in metadata:
            ws["F9"] = metadata["cond_pago"]
        if "telefono" in metadata:
            ws["M7"] = metadata["telefono"]
        if "direccion" in metadata:
            ws["D8"] = metadata["direccion"]
        if "ruc" in metadata:
            ws["M8"] = metadata["ruc"]

    def _write_items(self, ws, items: list[dict], start_row: int = 12):
        for i, item in enumerate(items):
            row = start_row + i
            qty = item.get("converted_qty", item.get("requested_qty", 0))
            ws.cell(row=row, column=2, value=qty)
            ws.cell(row=row, column=3, value=item.get("product_name", item.get("raw_product", "")))
            price = item.get("unit_price")
            if price is not None:
                ws.cell(row=row, column=11, value=float(price))

    def export_to_file(self, items: list[dict], output_path: str, metadata: dict | None = None):
        data = self.export(items, metadata)
        with open(output_path, "wb") as f:
            f.write(data)
