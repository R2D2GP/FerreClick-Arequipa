from __future__ import annotations

from datetime import date

from services.pos.services.pdf_report import (
    _aggregate_payments,
    _format_date,
    generate_report_pdf,
)


class TestFormatDate:
    def test_date_object(self):
        d = date(2026, 5, 25)
        assert _format_date(d) == "25-05-2026"

    def test_date_string(self):
        assert _format_date("2026-05-25") == "25-05-2026"

    def test_invalid_string(self):
        assert _format_date("invalid") == "invalid"


class TestAggregatePayments:
    def test_single_movement(self):
        items = [
            {
                "type": "income",
                "payments": [
                    {"method": "efectivo", "amount": 100.0},
                    {"method": "yape_eximp", "amount": 50.0},
                ],
            }
        ]
        result = _aggregate_payments(items)
        assert result["efectivo"] == 100.0
        assert result["yape_eximp"] == 50.0

    def test_multiple_movements(self):
        items = [
            {
                "type": "income",
                "payments": [{"method": "efectivo", "amount": 100.0}],
            },
            {
                "type": "income",
                "payments": [{"method": "efectivo", "amount": 50.0}],
            },
        ]
        result = _aggregate_payments(items)
        assert result["efectivo"] == 150.0

    def test_empty_items(self):
        assert _aggregate_payments([]) == {}


class TestPDFReportGenerator:
    def test_generates_pdf_bytes(self):
        items = [
            {
                "type": "income",
                "date": "2026-05-25",
                "concept": "Venta del dia",
                "total": 200.0,
                "payments": [
                    {"method": "efectivo", "amount": 150.0},
                    {"method": "yape_eximp", "amount": 50.0},
                ],
            },
            {
                "type": "expense",
                "date": "2026-05-25",
                "concept": "Pago flete",
                "total": 30.0,
                "payments": [
                    {"method": "flete_1", "amount": 30.0},
                ],
            },
        ]
        pdf_bytes = generate_report_pdf(
            date(2026, 5, 1), date(2026, 5, 25), items
        )
        assert isinstance(pdf_bytes, bytes)
        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")
        assert pdf_bytes.rstrip().endswith(b"%%EOF")

    def test_pdf_contains_uncompressed_data(self):
        items = [
            {
                "type": "income",
                "date": "2026-05-25",
                "concept": "Venta",
                "total": 500.0,
                "payments": [{"method": "efectivo", "amount": 500.0}],
            },
        ]
        pdf_bytes = generate_report_pdf(
            date(2026, 5, 1), date(2026, 5, 25), items
        )
        assert b"/Courier" in pdf_bytes
        assert b"/Type /Catalog" in pdf_bytes

    def test_empty_items(self):
        pdf_bytes = generate_report_pdf(
            date(2026, 5, 1), date(2026, 5, 25), []
        )
        assert isinstance(pdf_bytes, bytes)
        assert pdf_bytes.startswith(b"%PDF")
