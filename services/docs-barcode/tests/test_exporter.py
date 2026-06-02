"""Unit tests for BarcodeExporter.

Uses importlib to load the exporter module since the package name
contains hyphens (not valid in Python import statements).
"""
import importlib
import sys
from io import BytesIO
from pathlib import Path

import openpyxl
import pytest

# Ensure project root is FIRST in sys.path to avoid shadowing
# by pytest's auto-added package directories.
_project_root = str(Path(__file__).resolve().parent.parent.parent.parent)
if _project_root in sys.path:
    sys.path.remove(_project_root)
sys.path.insert(0, _project_root)
for _p in list(sys.path):
    if "docs-barcode" in _p and _p != _project_root:
        sys.path.remove(_p)

_exp_mod = importlib.import_module("services.docs-barcode.services.exporter")
BarcodeExporter = _exp_mod.BarcodeExporter


@pytest.fixture
def exporter():
    return BarcodeExporter()


@pytest.fixture
def sample_items():
    return [
        {
            "quantity": 10,
            "product_name": "Clavo para Calamina 2 1/2",
            "price": 12.50,
            "matched_product_name": "CLAVO PARA CALAMINA 2 1/2",
            "matched_product_id": "1",
            "match_score": 100.0,
            "needs_review": False,
            "barcode": "123456",
        },
        {
            "quantity": 5,
            "product_name": "Cemento Sol 42.5kg",
            "price": 35.00,
            "matched_product_name": "CEMENTO SOL 42.5KG",
            "matched_product_id": "2",
            "match_score": 95.5,
            "needs_review": False,
            "barcode": "234567",
        },
        {
            "quantity": 2,
            "product_name": "Producto Desconocido",
            "price": 99.99,
            "matched_product_name": "PERNO 3/8 X 2",
            "matched_product_id": "3",
            "match_score": 55.0,
            "needs_review": True,
            "barcode": "",
        },
    ]


class TestExportToExcel:
    """Tests for the export_to_excel method."""

    def test_export_returns_bytes(self, exporter, sample_items):
        """Export returns bytes (not None, not a file path)."""
        result = exporter.export_to_excel(sample_items)
        assert isinstance(result, bytes)
        assert len(result) > 0

    def test_export_valid_excel(self, exporter, sample_items):
        """Export creates a valid Excel file that can be opened by openpyxl."""
        result = exporter.export_to_excel(sample_items)
        wb = openpyxl.load_workbook(BytesIO(result))
        assert "Barcodes" in wb.sheetnames
        ws = wb["Barcodes"]
        assert ws is not None

    def test_export_header_row(self, exporter, sample_items):
        """First row contains correct headers."""
        result = exporter.export_to_excel(sample_items)
        wb = openpyxl.load_workbook(BytesIO(result))
        ws = wb["Barcodes"]

        expected_headers = [
            "Producto (Match)",
            "Código Barra",
            "Cantidad",
            "Precio",
        ]
        actual_headers = [ws.cell(row=1, column=c).value for c in range(1, 5)]
        assert actual_headers == expected_headers

    def test_export_data_rows(self, exporter, sample_items):
        """Data rows contain correct values."""
        result = exporter.export_to_excel(sample_items)
        wb = openpyxl.load_workbook(BytesIO(result))
        ws = wb["Barcodes"]

        # Row 2: first item (not reviewed)
        assert ws.cell(row=2, column=1).value == "CLAVO PARA CALAMINA 2 1/2"
        assert ws.cell(row=2, column=2).value == "123456"
        assert ws.cell(row=2, column=3).value == 10
        assert ws.cell(row=2, column=4).value == 12.50

        # Row 4: third item (needs review)
        assert ws.cell(row=4, column=1).value == "PERNO 3/8 X 2"
        assert ws.cell(row=4, column=3).value == 2

    def test_export_empty_items(self, exporter):
        """Exporting empty items list creates a file with just headers."""
        result = exporter.export_to_excel([])
        wb = openpyxl.load_workbook(BytesIO(result))
        ws = wb["Barcodes"]
        assert ws.max_row == 1
        assert ws.cell(row=1, column=1).value == "Producto (Match)"

    def test_export_freeze_panes(self, exporter, sample_items):
        """Header row should be frozen."""
        result = exporter.export_to_excel(sample_items)
        wb = openpyxl.load_workbook(BytesIO(result))
        ws = wb["Barcodes"]
        assert ws.freeze_panes == "A2"

    def test_export_header_styling(self, exporter, sample_items):
        """Headers should have bold font and colored fill."""
        result = exporter.export_to_excel(sample_items)
        wb = openpyxl.load_workbook(BytesIO(result))
        ws = wb["Barcodes"]

        cell = ws.cell(row=1, column=1)
        assert cell.font.bold is True
        assert cell.fill.start_color.rgb is not None

    def test_export_multiple_items(self, exporter):
        """Export with multiple items produces correct row count."""
        items = [
            {
                "quantity": i,
                "product_name": f"Product {i}",
                "price": float(i * 10),
                "matched_product_name": "",
                "matched_product_id": None,
                "match_score": None,
                "needs_review": True,
                "barcode": "",
            }
            for i in range(1, 11)
        ]
        result = exporter.export_to_excel(items)
        wb = openpyxl.load_workbook(BytesIO(result))
        ws = wb["Barcodes"]
        assert ws.max_row == 11
