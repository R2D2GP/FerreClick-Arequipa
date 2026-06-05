from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side


class BarcodeExporter:
    """Exports matched invoice items to an Excel file with barcode column."""

    HEADERS = [
        "Producto (Match)",
        "Código Barra",
        "Cantidad",
        "Precio",
    ]

    HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    HEADER_FILL = PatternFill(start_color="A0522D", end_color="A0522D", fill_type="solid")
    HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center")
    CELL_ALIGNMENT = Alignment(horizontal="center", vertical="center")
    BARCODE_FONT = Font(name="Ccode39", size=14)
    THIN_BORDER = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )
    REVIEW_FILL = PatternFill(start_color="FFF3CD", end_color="FFF3CD", fill_type="solid")

    def export_to_excel(self, items: list[dict]) -> bytes:
        """Create an Excel file from matched invoice items.

        Args:
            items: List of dicts with keys: quantity, product_name, price,
                   matched_product_name, matched_product_id, match_score,
                   needs_review, barcode.

        Returns:
            Bytes of the Excel file.
        """
        wb = Workbook()
        wb.properties.creator = "Arturo Apaza"
        wb.properties.category = "Ferre Click Arequipa v1.0 \u2014 \u00a9 2026"
        ws = wb.active
        ws.title = "Barcodes"

        num_cols = len(self.HEADERS)

        # Write header
        for col_idx in range(1, num_cols + 1):
            cell = ws.cell(row=1, column=col_idx, value=self.HEADERS[col_idx - 1])
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL
            cell.alignment = self.HEADER_ALIGNMENT
            cell.border = self.THIN_BORDER

        # Write data rows
        for row_idx, item in enumerate(items, start=2):
            needs_review = item.get("needs_review", True)
            barcode = self._get_barcode(item)
            matched = item.get("matched_product_name") or item.get("product_name", "")

            row_data = [
                matched,
                barcode,
                item.get("quantity", ""),
                item.get("price", ""),
            ]

            for col_idx, value in enumerate(row_data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.alignment = self.CELL_ALIGNMENT
                cell.border = self.THIN_BORDER
                if col_idx == 2 and barcode:
                    cell.font = self.BARCODE_FONT
                if needs_review:
                    cell.fill = self.REVIEW_FILL

        # Auto-adjust column widths
        for col_idx in range(1, num_cols + 1):
            letter = ws.cell(row=1, column=col_idx).column_letter
            ws.column_dimensions[letter].width = max(14, len(self.HEADERS[col_idx - 1]) + 4)
        # Extra width for barcode column
        ws.column_dimensions["B"].width = 22

        # Freeze header row
        ws.freeze_panes = "A2"

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        return output.getvalue()

    def _get_barcode(self, item: dict) -> str:
        """Extract barcode from the matched product data."""
        return item.get("barcode", "")
