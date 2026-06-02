import pytest
from httpx import AsyncClient

from services.quoting.parsers.nota_excel import NotaExcelParser
from services.quoting.services.matcher import TfidfMatcher


class TestNotaExcelParser:
    def test_parse_with_metadata(self):
        text = (
            "*Se\u00f1or(es)*: C. F. Marco Antonio\n"
            "*Vendedor*: 5\n"
            "*Condiciones de Venta*: contado\n"
            "\n"
            "200\tCodo de \u00bd IPS\n"
            "90\tTe de \u00bd\n"
            "80\tUni\u00f3n de \u00bd\n"
        )
        result = NotaExcelParser().parse(text)
        assert len(result["items"]) == 3
        assert result["items"][0] == {"cantidad": 200, "producto": "Codo de \u00bd IPS"}
        assert result["items"][1] == {"cantidad": 90, "producto": "Te de \u00bd"}
        assert result["items"][2] == {"cantidad": 80, "producto": "Uni\u00f3n de \u00bd"}
        assert result["metadata"]["cliente"] == "C. F. Marco Antonio"
        assert result["metadata"]["vendedor"] == "5"
        assert result["metadata"]["cond_pago"] == "contado"

    def test_parse_without_metadata(self):
        text = "200\tCodo IPS\n90\tTe IPS\n"
        result = NotaExcelParser().parse(text)
        assert len(result["items"]) == 2
        assert result["items"][0] == {"cantidad": 200, "producto": "Codo IPS"}
        assert result["items"][1] == {"cantidad": 90, "producto": "Te IPS"}
        assert result["metadata"] == {}

    def test_parse_empty_text(self):
        result = NotaExcelParser().parse("")
        assert result["items"] == []
        assert result["metadata"] == {}

    def test_parse_empty_lines(self):
        text = "\n\n200\tCodo IPS\n\n"
        result = NotaExcelParser().parse(text)
        assert len(result["items"]) == 1
        assert result["items"][0] == {"cantidad": 200, "producto": "Codo IPS"}

    def test_parse_float_qty(self):
        text = "2.5\tCodo IPS\n"
        result = NotaExcelParser().parse(text)
        assert result["items"][0] == {"cantidad": 2.5, "producto": "Codo IPS"}

    def test_parse_metadata_keys(self):
        text = (
            "*Cliente*: Juan Perez\n"
            "*Vendedor*: 3\n"
            "*Condici\u00f3n de Pago*: credito\n"
            "*Fecha*: 01/06/2026\n"
            "\n"
            "10\tProducto X\n"
        )
        result = NotaExcelParser().parse(text)
        assert result["metadata"]["cliente"] == "Juan Perez"
        assert result["metadata"]["vendedor"] == "3"
        assert result["metadata"]["cond_pago"] == "credito"
        assert result["metadata"]["fecha"] == "01/06/2026"

    def test_parse_multiline_metadata_then_items(self):
        text = (
            "*Se\u00f1ores*: Empresa XYZ\n"
            "10\tProducto A\n"
            "20\tProducto B\n"
        )
        result = NotaExcelParser().parse(text)
        assert result["metadata"]["cliente"] == "Empresa XYZ"
        assert len(result["items"]) == 2
        assert result["items"][0] == {"cantidad": 10, "producto": "Producto A"}
        assert result["items"][1] == {"cantidad": 20, "producto": "Producto B"}


@pytest.mark.asyncio
async def test_process_nota_endpoint(client: AsyncClient):
    text = (
        "*Se\u00f1or(es)*: C. F. Marco Antonio\n"
        "*Vendedor*: 5\n"
        "*Condiciones de Venta*: contado\n"
        "\n"
        "200\tCodo de \u00bd IPS\n"
        "90\tTe de \u00bd\n"
    )
    response = await client.post(
        "/api/v1/quotes/process-nota",
        json={"texto": text, "mode": "nota"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert len(data["items"]) == 2
    assert data["total_items"] == 2
    assert data["metadata_json"] is not None
    import json
    metadata = json.loads(data["metadata_json"])
    assert "cliente" in metadata
    assert metadata["cliente"] == "C. F. Marco Antonio"


@pytest.mark.asyncio
async def test_process_nota_endpoint_empty(client: AsyncClient):
    response = await client.post(
        "/api/v1/quotes/process-nota",
        json={"texto": "", "mode": "nota"},
    )
    assert response.status_code == 422


TEST_PRODUCTS_FOR_MATCHER = [
    {"id": "1", "name": "Codo IPS de 1/2 X 90", "price": 2.5},
    {"id": "2", "name": "Tee IPS de 1/2", "price": 1.2},
    {"id": "3", "name": "Union IPS de 1/2", "price": 0.8},
    {"id": "4", "name": "Tubo luz de 3/4 INYECTOPLAST", "price": 4.6},
    {"id": "5", "name": "Curva luz de 1 PLASTISUR", "price": 0.98},
    {"id": "6", "name": "Caja modular", "price": 0.0},
    {"id": "7", "name": "Universal IPS de 1", "price": 3.3},
]


class TestTfidfMatcher:
    def setup_method(self):
        self.matcher = TfidfMatcher(TEST_PRODUCTS_FOR_MATCHER)

    def test_match_exact(self):
        result = self.matcher.match("Codo IPS de 1/2 X 90")
        assert result is not None
        assert result.product_exacto == "Codo IPS de 1/2 X 90"

    def test_match_fuzzy_same_product(self):
        result = self.matcher.match("Codo de 1/2 IPS")
        assert result is not None
        assert "Codo" in result.product_exacto

    def test_match_te_variant(self):
        result = self.matcher.match("Te de 1/2")
        assert result is not None
        assert "Tee" in result.product_exacto or "Te" in result.product_exacto

    def test_match_union_no_accent(self):
        result = self.matcher.match("Union de 1/2")
        assert result is not None
        assert result.product_exacto == "Union IPS de 1/2"

    def test_match_tubo_luz(self):
        result = self.matcher.match("Tubo de luz 3/4 Coplas")
        assert result is not None
        assert "Tubo" in result.product_exacto
        assert "luz" in result.product_exacto.lower()

    def test_match_curva_luz(self):
        result = self.matcher.match("Curva de luz 1 Plana")
        assert result is not None
        assert "Curva" in result.product_exacto
        assert "luz" in result.product_exacto.lower()

    def test_match_caja_modular(self):
        result = self.matcher.match("Caja Modular pvc Paquete")
        assert result is not None
        assert "Caja" in result.product_exacto

    def test_match_no_product(self):
        result = self.matcher.match("ZXCVBNM PRODUCTO INEXISTENTE")
        assert result is None

    def test_match_empty(self):
        result = self.matcher.match("")
        assert result is None

    def test_match_empty_products(self):
        m = TfidfMatcher([])
        assert m.match("test") is None
