"""Unit tests for the PDFExtractor class.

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
    if "docs-reader" in _p and _p != _project_root:
        sys.path.remove(_p)

_ext_mod = importlib.import_module("services.docs-reader.services.extractor")
PDFExtractor = _ext_mod.PDFExtractor


@pytest.fixture
def extractor():
    return PDFExtractor()


# ── Vendor detection ────────────────────────────────────────────────


class TestVendorDetection:
    def test_detect_gerencia(self, extractor):
        text = "Nota de Venta - Gerencia\nCliente: Juan Perez"
        vendor = extractor.extract_vendor(text)
        assert vendor is not None
        assert vendor.code == "GER"
        assert vendor.name == "Gerencia"
        assert vendor.zone == "Arequipa"

    def test_detect_sidney(self, extractor):
        text = "Vendedor: Sidney\nTotal: S/ 150.00"
        vendor = extractor.extract_vendor(text)
        assert vendor is not None
        assert vendor.code == "SID"
        assert vendor.name == "Sidney"

    def test_detect_carlos(self, extractor):
        text = "Carlos\nCliente: Maria Lopez"
        vendor = extractor.extract_vendor(text)
        assert vendor is not None
        assert vendor.code == "CAR"
        assert vendor.name == "Carlos"

    def test_detect_fabricio(self, extractor):
        text = "Venta - Fabricio\nDireccion: Av. Principal 123"
        vendor = extractor.extract_vendor(text)
        assert vendor is not None
        assert vendor.code == "FAB"
        assert vendor.name == "Fabricio"

    def test_detect_aracely(self, extractor):
        text = "Nota de Aracely\nTotal: S/ 200.00"
        vendor = extractor.extract_vendor(text)
        assert vendor is not None
        assert vendor.code == "ARA"
        assert vendor.name == "Aracely"

    def test_detect_margarita(self, extractor):
        text = "Margarita - Nota de Venta\nCliente: Ana"
        vendor = extractor.extract_vendor(text)
        assert vendor is not None
        assert vendor.code == "MAR"
        assert vendor.name == "Margarita"

    def test_no_vendor(self, extractor):
        text = "Document without any vendor name\nTotal: S/ 100.00"
        vendor = extractor.extract_vendor(text)
        assert vendor is None

    def test_case_insensitive(self, extractor):
        text = "gerencia\nCliente: Test"
        vendor = extractor.extract_vendor(text)
        assert vendor is not None
        assert vendor.code == "GER"
        assert vendor.name == "Gerencia"


# ── Client extraction ───────────────────────────────────────────────


class TestClientExtraction:
    def test_cliente_with_colon(self, extractor):
        text = "Cliente: Juan Perez\nDireccion: Av. Siempre Viva"
        client = extractor.extract_client(text)
        assert client == "Juan Perez"

    def test_cliente_without_colon(self, extractor):
        text = "Cliente Maria Lopez\nTotal: S/ 500.00"
        client = extractor.extract_client(text)
        assert client == "Maria Lopez"

    def test_senor(self, extractor):
        text = "Sr(a): Carlos Mendoza\nDireccion: Calle 123"
        client = extractor.extract_client(text)
        assert "Carlos Mendoza" in client

    def test_no_client(self, extractor):
        text = "This document has no client information\nTotal: S/ 100.00"
        client = extractor.extract_client(text)
        assert client is None


# ── Total extraction ────────────────────────────────────────────────


class TestTotalExtraction:
    def test_total_with_colon(self, extractor):
        text = "Total: S/ 150.50\nNota N° 123"
        total = extractor.extract_total(text)
        assert total == 150.50

    def test_total_uppercase(self, extractor):
        text = "TOTAL: S/ 2500.00"
        total = extractor.extract_total(text)
        assert total == 2500.00

    def test_total_with_slash(self, extractor):
        text = "Total S/ 75.00"
        total = extractor.extract_total(text)
        assert total == 75.00

    def test_total_with_commas(self, extractor):
        text = "Total: S/ 1,500.50"
        total = extractor.extract_total(text)
        assert total == 1500.50

    def test_importe(self, extractor):
        text = "Importe: S/ 320.00"
        total = extractor.extract_total(text)
        assert total == 320.00

    def test_no_total(self, extractor):
        text = "This document has no total amount mentioned"
        total = extractor.extract_total(text)
        assert total is None


# ── Note number extraction ──────────────────────────────────────────


class TestNoteNumberExtraction:
    def test_nota_n_with_colon(self, extractor):
        text = "Nota N°: 12345\nCliente: Test"
        note = extractor.extract_note_number(text)
        assert note == "12345"

    def test_nota_numero(self, extractor):
        text = "Nota Número: 67890\nTotal: S/ 100.00"
        note = extractor.extract_note_number(text)
        assert note == "67890"

    def test_nota_without_colon(self, extractor):
        text = "NOTA N° 54321\nCliente: Test"
        note = extractor.extract_note_number(text)
        assert note == "54321"

    def test_numero_simple(self, extractor):
        text = "Número: 98765\nDireccion: Calle"
        note = extractor.extract_note_number(text)
        assert note == "98765"

    def test_no_note_number(self, extractor):
        text = "Document without note number\nTotal: S/ 50.00"
        note = extractor.extract_note_number(text)
        assert note is None

    def test_standalone_degree_symbol(self, extractor):
        """Mno. N° 9501 format — no Nota prefix, N° standalone."""
        text = "Tienda - Mno. N° 9501\nCliente: Test"
        note = extractor.extract_note_number(text)
        assert note == "9501"

    def test_standalone_numero_sign(self, extractor):
        """Nº format with ordinal indicator instead of degree."""
        text = "Documento Nº 12345\nDirección: Calle"
        note = extractor.extract_note_number(text)
        assert note == "12345"


# ── Date extraction ─────────────────────────────────────────────────


class TestDateExtraction:
    def test_date_dd_mm_yyyy(self, extractor):
        text = "Fecha: 15/03/2024\nCliente: Test"
        date = extractor.extract_date(text)
        assert date == "15/03/2024"

    def test_date_without_label(self, extractor):
        text = "Document date 20/12/2024\nTotal: S/ 100.00"
        date = extractor.extract_date(text)
        assert date == "20/12/2024"

    def test_date_iso_format(self, extractor):
        text = "2024-03-15\nCliente: Test"
        date = extractor.extract_date(text)
        assert date == "2024-03-15"

    def test_no_date(self, extractor):
        text = "Document without any date\nTotal: S/ 50.00"
        date = extractor.extract_date(text)
        assert date is None


# ── Address extraction ──────────────────────────────────────────────


class TestAddressExtraction:
    def test_direccion_with_colon(self, extractor):
        text = "Dirección: Av. Principal 123\nCliente: Test"
        address = extractor.extract_address(text)
        assert address == "Av. Principal 123"

    def test_dir_abbreviation(self, extractor):
        text = "Dir: Calle Los Olivos 456\nNota N° 123"
        address = extractor.extract_address(text)
        assert address == "Calle Los Olivos 456"

    def test_no_address(self, extractor):
        text = "Document without address\nTotal: S/ 50.00"
        address = extractor.extract_address(text)
        assert address is None

    def test_carbon_copy_same_line(self, extractor):
        """Carbon-copy PDF: same label repeats on same line."""
        text = "Dirección: Congata             Dirección: Congata"
        address = extractor.extract_address(text)
        assert address == "Congata"

    def test_address_then_ruc_same_line(self, extractor):
        text = "Dirección: Congata             RUC: 12345678901"
        address = extractor.extract_address(text)
        assert address == "Congata"

    def test_direc_abbreviation(self, extractor):
        text = "Direc.: Jr. Las Flores 789\nNota: 001"
        address = extractor.extract_address(text)
        assert address == "Jr. Las Flores 789"

    def test_domicilio_pattern(self, extractor):
        text = "Domicilio: Av. Siempre Viva 742\nTotal: S/ 200"
        address = extractor.extract_address(text)
        assert address == "Av. Siempre Viva 742"

    def test_ubicacion_pattern(self, extractor):
        text = "Ubicación: Zona Industrial\nCliente: Test"
        address = extractor.extract_address(text)
        assert address == "Zona Industrial"

    def test_lugar_pattern(self, extractor):
        text = "Lugar: Cerro Colorado\nTeléfono: 555-1234"
        address = extractor.extract_address(text)
        assert address == "Cerro Colorado"


# ── Zone detection ──────────────────────────────────────────────────


class TestZoneDetection:
    def test_gerencia_zone(self, extractor):
        zone = extractor.detect_zone("GER")
        assert zone == "Arequipa"

    def test_sidney_zone(self, extractor):
        zone = extractor.detect_zone("SID")
        assert zone == "Arequipa"

    def test_unknown_vendor_zone(self, extractor):
        zone = extractor.detect_zone("UNKNOWN")
        assert zone is None

    def test_fallback_zone_returns_none(self, extractor):
        zone = extractor._fallback_zone("5")
        assert zone is None

    def test_fallback_zone_returns_none_for_any_code(self, extractor):
        zone = extractor._fallback_zone("V5")
        assert zone is None


# ── Full document processing ────────────────────────────────────────


class TestProcessText:
    def test_process_gerencia_note(self, extractor):
        """Simulate processing a full document with text patterns."""
        text = (
            "Nota N°: 12345\n"
            "Gerencia\n"
            "Fecha: 15/03/2024\n"
            "Cliente: Juan Perez\n"
            "Dirección: Av. Principal 123\n"
            "Total: S/ 1500.50\n"
        )
        extracted = extractor.process_text(text)
        assert extracted["vendor"] == "Gerencia"
        assert extracted["client_name"] == "Juan Perez"
        assert extracted["total"] == 1500.50
        assert extracted["date"] == "15/03/2024"
        assert extracted["address"] == "Av. Principal 123"
        assert extracted["note_number"] == "12345"
        assert extracted["zone"] == "Arequipa"

    def test_process_sidney_note(self, extractor):
        text = (
            "Sidney\n"
            "Cliente: Maria Lopez\n"
            "Total: S/ 850.00\n"
            "Nota N°: 67890\n"
        )
        extracted = extractor.process_text(text)
        assert extracted["vendor"] == "Sidney"
        assert extracted["client_name"] == "Maria Lopez"
        assert extracted["total"] == 850.00
        assert extracted["note_number"] == "67890"
        assert extracted["zone"] == "Arequipa"

    def test_process_margarita_note_no_zone(self, extractor):
        """Simulate Margarita PDF: code-based vendor, no zone -> zone stays None."""
        vendor_map = {"5": {"name": "Margarita", "zone": None}}
        text = (
            "Código vendedor: 5\n"
            "Mno. N° 9501\n"
            "Señor(es): F. Alan\n"
            "Dirección: Pedregal\n"
            "Total: S/. 800.20\n"
            "Fecha: 01/06/2026\n"
        )
        extracted = extractor.process_text(text, vendor_map=vendor_map)
        assert extracted["vendor"] == "Margarita"
        assert extracted["client_name"] == "F. Alan"
        assert extracted["total"] == 800.20
        assert extracted["date"] == "01/06/2026"
        assert extracted["address"] == "Pedregal"
        assert extracted["note_number"] == "9501"
        assert extracted["zone"] is None  # _fallback_zone returns None now
