from rapidfuzz import fuzz
from rapidfuzz import process as fuzz_process


class BarcodeMatcher:
    """Fuzzy-matches extracted product lines against the catalog."""

    def __init__(self, products: list[dict]):
        """Initialize with a list of catalog products.

        Each product dict should have: id, name, price, barcode.
        The product name is uppercased for consistent matching.
        """
        self.products = products
        # Build a lookup dict: uppercased name -> product
        self._lookup: dict[str, dict] = {}
        self._names: list[str] = []
        for p in products:
            key = (p.get("name") or "").upper().strip()
            if key:
                self._lookup[key] = p
                self._names.append(key)

    def match(self, product_name: str) -> dict | None:
        """Find the best catalog match for a product name.

        Uses rapidfuzz WRatio for fuzzy string matching.

        Args:
            product_name: The product name extracted from the invoice.

        Returns:
            Dict with keys: product_id, product_name, score, needs_review, barcode
            Or None if no products are available.
        """
        if not self._names:
            return None

        name = product_name.upper().strip()
        if not name:
            return None

        # Try exact match first
        if name in self._lookup:
            product = self._lookup[name]
            return {
                "product_id": product["id"],
                "product_name": product["name"],
                "score": 100.0,
                "needs_review": False,
                "barcode": product.get("barcode", ""),
            }

        # Fuzzy match using WRatio scorer
        result = fuzz_process.extractOne(
            name,
            self._names,
            scorer=fuzz.WRatio,
        )
        if result is None:
            return None

        best_name, score = result[0], result[1]
        product = self._lookup[best_name]
        needs_review = score < 80.0

        return {
            "product_id": product["id"],
            "product_name": product["name"],
            "score": round(score, 2),
            "needs_review": needs_review,
            "barcode": product.get("barcode", ""),
        }

    def batch_match(self, items: list[dict]) -> list[dict]:
        """Match a batch of extracted items against the catalog.

        Each item is enriched with match results.

        Args:
            items: List of dicts with at least a 'product_name' key.

        Returns:
            List of items enriched with match data.
        """
        results = []
        for item in items:
            product_name = item.get("product_name", "")
            match_result = self.match(product_name)

            enriched = dict(item)
            if match_result:
                enriched["matched_product_id"] = match_result["product_id"]
                enriched["matched_product_name"] = match_result["product_name"]
                enriched["match_score"] = match_result["score"]
                enriched["needs_review"] = match_result["needs_review"]
                enriched["barcode"] = match_result["barcode"]
            else:
                enriched["matched_product_id"] = None
                enriched["matched_product_name"] = None
                enriched["match_score"] = None
                enriched["needs_review"] = True
                enriched["barcode"] = ""

            results.append(enriched)

        return results
