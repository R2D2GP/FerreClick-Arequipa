"""Unit tests for the InvoiceExtractor class.

Uses importlib to load the extractor module since the package name
contains hyphens (not valid in Python import statements).
"""
import importlib
import sys
from pathlib import Path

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

_ext_mod = importlib.import_module("services.docs-barcode.services.extractor")
InvoiceExtractor = _ext_mod.InvoiceExtractor


@pytest.fixture
def extractor():
    return InvoiceExtractor()


class TestProductLineExtraction:
    """Tests for extract_product_lines."""

    def test_basic_product_lines(self, extractor):
        """Extract simple product lines with quantity and name."""
        text = "5 Clavo para Calamina 2 1/2\n10 Pernos 3/8\n2 Bolsa Cemento 42.5kg"
        lines = extractor.extract_product_lines(text)
        assert len(lines) == 3
        assert lines[0]["quantity"] == 5
        assert "Clavo" in lines[0]["product_name"]
        assert lines[1]["quantity"] == 10
        assert lines[2]["quantity"] == 2

    def test_product_with_price(self, extractor):
        """Extract product lines where a price is at the end."""
        text = "10 Clavo Calamina 12.50\n5 Cemento Sol 35.00"
        lines = extractor.extract_product_lines(text)
        assert len(lines) == 2
        assert lines[0]["price"] == 12.50
        assert "Cemento" in lines[1]["product_name"]
        assert lines[1]["price"] == 35.00

    def test_decimal_quantity(self, extractor):
        """Extract product lines with decimal quantities."""
        text = "2.5 Metro Cable 10mm\n1.5 Bolsa Yeso 15kg"
        lines = extractor.extract_product_lines(text)
        assert len(lines) == 2
        assert lines[0]["quantity"] == 2.5
        assert lines[1]["quantity"] == 1.5

    def test_no_product_lines(self, extractor):
        """Empty text returns no lines."""
        assert extractor.extract_product_lines("") == []

    def test_metadata_lines_skipped(self, extractor):
        """Lines that look like metadata (TOTAL, FECHA, etc.) are skipped."""
        text = "10 Clavos 3/8\nTOTAL 150.00\nFECHA 15/03/2024\n5 Pernos"
        lines = extractor.extract_product_lines(text)
        assert len(lines) == 2
        assert lines[0]["quantity"] == 10
        assert lines[1]["quantity"] == 5

    def test_text_without_numbers(self, extractor):
        """Text with no numbers at start returns no lines."""
        text = "Nota de Venta\nCliente: Juan Perez\nDireccion: Av. Principal"
        lines = extractor.extract_product_lines(text)
        assert len(lines) == 0


class TestProductNameCleaning:
    """Tests for clean_product_name."""

    def test_remove_parenthesized_price(self, extractor):
        """Remove prices in parentheses from product names."""
        cleaned = extractor.clean_product_name("Clavo Calamina (S/ 12.50)")
        assert "12.50" not in cleaned
        assert cleaned.strip() == "Clavo Calamina"

    def test_remove_currency_amount(self, extractor):
        """Remove standalone currency amounts."""
        cleaned = extractor.clean_product_name("Cemento Sol S/35.00")
        assert "S/35.00" not in cleaned
        assert "Cemento Sol" in cleaned

    def test_normalize_whitespace(self, extractor):
        """Multiple spaces are collapsed into one."""
        cleaned = extractor.clean_product_name("Clavo   para   Calamina")
        assert cleaned == "Clavo para Calamina"

    def test_empty_string(self, extractor):
        """Empty string returns empty string."""
        assert extractor.clean_product_name("") == ""


class TestFullPipeline:
    """Tests for the complete process_invoice pipeline."""

    def test_process_invoice_no_file(self, extractor):
        """process_invoice with nonexistent file should raise."""
        with pytest.raises(FileNotFoundError):
            extractor.process_invoice("/nonexistent/file.pdf")

    def test_process_empty_text_pdf(self, tmp_path, extractor, monkeypatch):
        """Simulate extracting from a PDF that yields no text."""

        def mock_extract(filepath):
            return ""

        monkeypatch.setattr(extractor, "_extract_left_column_text", mock_extract)
        monkeypatch.setattr(extractor, "extract_text", mock_extract)
        result = extractor.process_invoice(str(tmp_path / "dummy.pdf"))
        assert result == []

    def test_process_with_product_lines(self, tmp_path, extractor, monkeypatch):
        """Simulate extracting from a PDF with product lines."""

        def mock_extract(filepath):
            return "10 Clavos 3/8\n5 Cemento Sol 35.00\nTOTAL 235.00"

        monkeypatch.setattr(extractor, "_extract_left_column_text", mock_extract)
        result = extractor.process_invoice(str(tmp_path / "dummy.pdf"))
        assert len(result) == 2
        assert result[0]["quantity"] == 10
        assert result[1]["quantity"] == 5
        assert result[1]["price"] == 35.00
