import os

from openpyxl import load_workbook

from services.quoting.services.exporter import TEMPLATE_PATH


def test_export_creates_excel(test_exporter):
    items = [
        {"raw_product": "CODO IPS 1/2", "unit_price": 2.50, "converted_qty": 100},
    ]
    data = test_exporter.export(items)
    assert len(data) > 0
    assert isinstance(data, bytes)


def test_export_contains_items(test_exporter):
    items = [
        {"raw_product": "CODO IPS 1/2", "product_name": "CODO IPS 1/2 X 90",
         "unit_price": 2.50, "converted_qty": 100},
        {"raw_product": "TEE IPS 3/4", "product_name": "TEE IPS 3/4",
         "unit_price": 3.00, "converted_qty": 20},
    ]
    data = test_exporter.export(items)
    assert len(data) > 200


def test_export_template_exists():
    assert os.path.exists(TEMPLATE_PATH), f"Template not found: {TEMPLATE_PATH}"
    wb = load_workbook(TEMPLATE_PATH)
    assert wb.active is not None


def test_export_with_metadata(test_exporter):
    items = [
        {"raw_product": "CODO IPS 1/2", "unit_price": 2.50, "converted_qty": 100},
    ]
    metadata = {
        "cliente": "Juan Perez",
        "fecha": "27/05/2026",
        "vendedor": "Carlos",
    }
    data = test_exporter.export(items, metadata)
    assert len(data) > 0


def test_export_empty_items(test_exporter):
    data = test_exporter.export([])
    assert len(data) > 0
