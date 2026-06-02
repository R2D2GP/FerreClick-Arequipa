
from services.quoting.services.matcher import MatchResult


def _make_product_info(bolsita=10, bolson=100, price=2.50):
    return MatchResult(
        product_exacto="CODO IPS 1/2 X 90",
        product_id="a1111111-1111-1111-1111-111111111111",
        cantidad_bolsita=bolsita,
        cantidad_bolson=bolson,
        price=price,
        score=95.0,
    )


def test_convert_bolson(test_converter):
    info = _make_product_info()
    result = test_converter.convert(4, "BOLSON", info)
    assert result.cantidad == 400
    assert result.unidad == "UNIDAD"
    assert result.desglose is not None
    assert result.desglose["bolsones"] == 4
    assert result.desglose["por_bolson"] == 100


def test_convert_bolsita(test_converter):
    info = _make_product_info()
    result = test_converter.convert(2, "BOLSITA", info)
    assert result.cantidad == 20
    assert result.unidad == "UNIDAD"
    assert result.desglose["bolsitas"] == 2


def test_convert_paquete(test_converter):
    info = _make_product_info()
    result = test_converter.convert(3, "PAQUETE", info)
    assert result.cantidad == 300
    assert result.unidad == "UNIDAD"


def test_convert_unidad(test_converter):
    info = _make_product_info()
    result = test_converter.convert(5, "UNIDAD", info)
    assert result.cantidad == 5
    assert result.unidad == "UNIDAD"


def test_convert_bolson_no_qty(test_converter):
    info = _make_product_info(bolsita=0, bolson=0)
    result = test_converter.convert(4, "BOLSON", info)
    assert result.cantidad == 4
    assert result.unidad == "UNIDAD"


def test_calculate_price(test_converter):
    price = test_converter.calculate_price(100, 2.50)
    assert price == 250.00


def test_calculate_price_no_unit_price(test_converter):
    price = test_converter.calculate_price(100, None)
    assert price is None


def test_convert_total_with_desglose(test_converter):
    info = _make_product_info(bolsita=10, bolson=100)
    result = test_converter.convert(250, "TOTAL", info)
    assert result.cantidad == 250
    assert result.unidad == "UNIDAD"
    assert result.desglose is not None
    assert "bolsones" in result.desglose
    assert "bolsitas" in result.desglose


def test_convert_bolson_alt_spelling(test_converter):
    info = _make_product_info()
    result = test_converter.convert(4, "BOLSON", info)
    assert result.cantidad == 400
    assert result.unidad == "UNIDAD"


def test_convert_bolsones_plural(test_converter):
    info = _make_product_info()
    result = test_converter.convert(4, "BOLSONES", info)
    assert result.cantidad == 400
    assert result.unidad == "UNIDAD"
    assert result.desglose["bolsones"] == 4
    assert result.desglose["por_bolson"] == 100


def test_convert_bolsitas_plural(test_converter):
    info = _make_product_info()
    result = test_converter.convert(2, "BOLSITAS", info)
    assert result.cantidad == 20
    assert result.unidad == "UNIDAD"
    assert result.desglose["bolsitas"] == 2


def test_convert_paquetes_plural(test_converter):
    info = _make_product_info()
    result = test_converter.convert(3, "PAQUETES", info)
    assert result.cantidad == 300
    assert result.unidad == "UNIDAD"


def test_convert_cajas(test_converter):
    info = _make_product_info()
    result = test_converter.convert(3, "CAJA", info)
    assert result.cantidad == 300
    assert result.unidad == "UNIDAD"
    assert result.desglose is not None
    assert result.desglose["cajas"] == 3
    assert result.desglose["por_caja"] == 100


def test_convert_cajas_plural(test_converter):
    info = _make_product_info()
    result = test_converter.convert(3, "CAJAS", info)
    assert result.cantidad == 300
    assert result.unidad == "UNIDAD"
    assert result.desglose["cajas"] == 3


def test_convert_cajon(test_converter):
    info = _make_product_info()
    result = test_converter.convert(2, "CAJÓN", info)
    assert result.cantidad == 200
    assert result.unidad == "UNIDAD"
    assert result.desglose["cajas"] == 2


def test_convert_cajones(test_converter):
    info = _make_product_info()
    result = test_converter.convert(2, "CAJONES", info)
    assert result.cantidad == 200
    assert result.unidad == "UNIDAD"
    assert result.desglose["cajas"] == 2


def test_convert_caja_no_bulk(test_converter):
    info = _make_product_info(bolsita=10, bolson=0)
    result = test_converter.convert(3, "CAJA", info)
    assert result.cantidad == 3
    assert result.unidad == "UNIDAD"


def test_convert_caja_no_info(test_converter):
    result = test_converter.convert(3, "CAJA", None)
    assert result.cantidad == 3
    assert result.unidad == "UNIDAD"


def test_convert_unidades_plural(test_converter):
    info = _make_product_info()
    result = test_converter.convert(5, "UNIDADES", info)
    assert result.cantidad == 5
    assert result.unidad == "UNIDAD"
