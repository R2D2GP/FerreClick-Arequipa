import io
import re
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill


class DocsExporter:
    """Export extracted document data to Excel format."""

    HEADERS = ["Nota N°", "Vendedor", "Cliente", "Total", "Mes", "Zona"]

    @staticmethod
    def _clean(value: str | None) -> str:
        if not value:
            return ""
        return re.sub(r"\s*\([^)]*\)", "", value).strip()

    def _extract_month(self, date_str: str | None) -> str:
        """Extract month name from a date string."""
        if not date_str:
            return ""
        for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
            try:
                dt = datetime.strptime(date_str, fmt)
                months = [
                    "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                    "Julio", "Agosto", "Setiembre", "Octubre", "Noviembre", "Diciembre",
                ]
                return months[dt.month]
            except (ValueError, IndexError):
                continue
        return ""

    def export_to_excel(self, documents: list[dict]) -> bytes:
        """Create an Excel workbook from document data and return as bytes.

        Columns: Nota N°, Vendedor, Cliente, Total, Mes, Zona
        """
        wb = Workbook()
        wb.properties.creator = "Arturo Apaza"
        wb.properties.category = "Ferre Click Arequipa v1.0 \u2014 \u00a9 2026"
        ws = wb.active
        ws.title = "Documentos"

        # Header styling
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1E4D7A", end_color="1E4D7A", fill_type="solid")

        # Write headers
        for col_idx, header in enumerate(self.HEADERS, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill

        # Write data rows
        for row_idx, doc in enumerate(documents, start=2):
            ws.cell(row=row_idx, column=1, value=doc.get("note_number") or "")
            ws.cell(row=row_idx, column=2, value=self._clean(doc.get("vendor")))
            ws.cell(row=row_idx, column=3, value=self._clean(doc.get("client_name")))
            total = doc.get("total")
            ws.cell(row=row_idx, column=4, value=total if total is not None else "")
            ws.cell(
                row=row_idx,
                column=5,
                value=self._extract_month(doc.get("date")),
            )
            ws.cell(row=row_idx, column=6, value=doc.get("zone") or "")

        # Auto-adjust column widths
        for col in ws.columns:
            max_length = 0
            col_letter = col[0].column_letter
            for cell in col:
                try:
                    if cell.value:
                        # Approximate width — account for accented characters
                        length = len(str(cell.value)) + 2
                        if length > max_length:
                            max_length = length
                except (ValueError, TypeError):
                    pass
            ws.column_dimensions[col_letter].width = max(max_length, 12)

        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output.getvalue()
