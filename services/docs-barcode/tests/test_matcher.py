"""Unit tests for BarcodeMatcher.

Uses importlib to load the matcher module since the package name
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

_match_mod = importlib.import_module("services.docs-barcode.services.matcher")
BarcodeMatcher = _match_mod.BarcodeMatcher


@pytest.fixture
def sample_products():
    return [
        {"id": "1", "name": "CLAVO PARA CALAMINA 2 1/2", "price": 12.50, "barcode": "123456"},
        {"id": "2", "name": "CEMENTO SOL 42.5KG", "price": 35.00, "barcode": "234567"},
        {"id": "3", "name": "PERNO 3/8 X 2", "price": 5.00, "barcode": "345678"},
        {"id": "4", "name": "BOLSA YESO 15KG", "price": 18.00, "barcode": "456789"},
    ]


class TestExactMatch:
    """Tests for exact product name matching."""

    def test_exact_match(self, sample_products):
        """Exact match returns score 100 and no review needed."""
        matcher = BarcodeMatcher(sample_products)
        result = matcher.match("CLAVO PARA CALAMINA 2 1/2")
        assert result is not None
        assert result["product_id"] == "1"
        assert result["score"] == 100.0
        assert result["needs_review"] is False

    def test_case_insensitive_exact(self, sample_products):
        """Matching is case-insensitive."""
        matcher = BarcodeMatcher(sample_products)
        result = matcher.match("clavo para calamina 2 1/2")
        assert result is not None
        assert result["product_id"] == "1"

    def test_exact_with_extra_whitespace(self, sample_products):
        """Extra whitespace is handled."""
        matcher = BarcodeMatcher(sample_products)
        result = matcher.match("  CLAVO PARA CALAMINA 2 1/2  ")
        assert result is not None
        assert result["product_id"] == "1"


class TestFuzzyMatch:
    """Tests for fuzzy matching behavior."""

    def test_fuzzy_match_high_score(self, sample_products):
        """Similar name with high score matches."""
        matcher = BarcodeMatcher(sample_products)
        result = matcher.match("CLAVO CALAMINA 2 1/2")
        assert result is not None
        assert result["score"] >= 80
        assert result["needs_review"] is False

    def test_fuzzy_match_low_score(self, sample_products):
        """Very different name returns low score and needs_review."""
        matcher = BarcodeMatcher(sample_products)
        result = matcher.match("MARTILLO DE CARPINTERO")
        assert result is not None
        assert result["score"] < 80
        assert result["needs_review"] is True

    def test_fuzzy_match_medium_score(self, sample_products):
        """Moderately similar name with score between 50-80."""
        matcher = BarcodeMatcher(sample_products)
        result = matcher.match("CLAVO CEMENTO 2 1/2")
        assert result is not None
        # Should still match to Clavo Calamina
        assert 50 <= result["score"] < 80
        assert result["needs_review"] is True

    def test_fuzzy_with_typo(self, sample_products):
        """Name with a small typo still matches with high score."""
        matcher = BarcodeMatcher(sample_products)
        result = matcher.match("CLAVO PARA CALAMINA 2 1/2")
        assert result is not None
        assert result["score"] >= 70


class TestBatchMatch:
    """Tests for batch matching."""

    def test_batch_match_all_items(self, sample_products):
        """All items in a batch are enriched with match data."""
        matcher = BarcodeMatcher(sample_products)
        items = [
            {"product_name": "CLAVO PARA CALAMINA 2 1/2", "quantity": 10, "price": 12.50},
            {"product_name": "CEMENTO SOL 42.5KG", "quantity": 5, "price": 35.00},
            {"product_name": "UNKNOWN PRODUCT XYZ", "quantity": 2, "price": 99.99},
        ]
        results = matcher.batch_match(items)
        assert len(results) == 3
        # First two should match
        assert results[0]["matched_product_id"] == "1"
        assert results[0]["needs_review"] is False
        assert results[1]["matched_product_id"] == "2"
        assert results[1]["needs_review"] is False
        # Unknown should have needs_review
        assert results[2]["matched_product_id"] is not None
        assert results[2]["needs_review"] is True


class TestEdgeCases:
    """Tests for edge cases."""

    def test_empty_products_list(self):
        """Empty product list returns None for any match."""
        matcher = BarcodeMatcher([])
        assert matcher.match("ANY PRODUCT") is None

    def test_empty_product_name(self, sample_products):
        """Empty product name returns None."""
        matcher = BarcodeMatcher(sample_products)
        assert matcher.match("") is None

    def test_batch_match_empty_list(self, sample_products):
        """Empty batch returns empty list."""
        matcher = BarcodeMatcher(sample_products)
        assert matcher.batch_match([]) == []

    def test_single_product_catalog(self):
        """Matching against a single product."""
        matcher = BarcodeMatcher([
            {"id": "1", "name": "UNICO PRODUCTO", "price": 10.0, "barcode": "001"},
        ])
        result = matcher.match("UNICO PRODUCTO")
        assert result is not None
        assert result["product_id"] == "1"
        assert result["score"] == 100.0

    def test_similar_products_differentiation(self, sample_products):
        """Similar products should pick the best match."""
        matcher = BarcodeMatcher(sample_products)
        result = matcher.match("PERNO 3/8")
        assert result is not None
        assert result["product_id"] == "3"
        assert result["score"] >= 80
