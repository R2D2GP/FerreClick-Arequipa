

def test_match_exact_product(test_matcher):
    result = test_matcher.match("CODO IPS 1/2 X 90")
    assert result is not None
    assert result.product_exacto == "CODO IPS 1/2 X 90"
    assert result.score >= 80
    assert result.price == 2.50


def test_match_fuzzy_product(test_matcher):
    result = test_matcher.match("codo IPS 1/2 x 90")
    assert result is not None
    assert result.score >= 80


def test_match_no_product(test_matcher):
    result = test_matcher.match("XYZ PRODUCTO INEXISTENTE 999")
    assert result is None


def test_match_edge_case(test_matcher):
    result = test_matcher.match("")
    assert result is None
    result = test_matcher.match(None)
    assert result is None


def test_match_batch(test_matcher):
    results = test_matcher.match_batch([
        "CODO IPS 1/2 X 90",
        "XYZ INEXISTENTE",
    ])
    assert len(results) == 2
    assert results[0] is not None
    assert results[0].price == 2.50
    assert results[1] is None


def test_search_suggestions(test_matcher):
    suggestions = test_matcher.search_suggestions("codo", limit=3)
    assert len(suggestions) >= 1
    assert suggestions[0]["score"] >= 80


def test_search_suggestions_empty(test_matcher):
    suggestions = test_matcher.search_suggestions("")
    assert suggestions == []


def test_match_product_with_bulk_and_pouch(test_matcher):
    result = test_matcher.match("TEE IPS 3/4")
    assert result is not None
    assert result.cantidad_bolsita == 8
    assert result.cantidad_bolson == 50
    assert result.price == 3.00
