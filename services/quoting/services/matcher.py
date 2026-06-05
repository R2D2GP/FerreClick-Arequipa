import re
import time
from dataclasses import dataclass

from rapidfuzz import fuzz, process, utils

from services.shared.config import settings

_FRACTION_MAP = {
    "½": "1/2",
    "¼": "1/4",
    "¾": "3/4",
    "⅓": "1/3",
    "⅔": "2/3",
    "⅛": "1/8",
    "⅜": "3/8",
    "⅝": "5/8",
    "⅞": "7/8",
}
_FRACTION_RE = re.compile("|".join(re.escape(k) for k in _FRACTION_MAP))


def _normalize_query(text: str) -> str:
    return _FRACTION_RE.sub(lambda m: _FRACTION_MAP[m.group(0)], text)


def _product_processor(s: str) -> str:
    s = _normalize_query(s)
    s = s.lower()
    s = re.sub(r"[^a-z0-9áéíóúñü/ ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _hybrid_scorer(s1: str, s2: str, score_cutoff: float | None = None) -> float:
    base = fuzz.token_sort_ratio(s1, s2)
    t1 = set(s1.split())
    t2 = set(s2.split())
    if not t1:
        score = round(base, 1)
    else:
        common = t1 & t2
        coverage = len(common) / len(t1)
        score = round(base + coverage * 20, 1)
    if score_cutoff is not None and score < score_cutoff:
        return 0
    return score


@dataclass
class MatchResult:
    product_exacto: str
    product_id: str
    cantidad_bolsita: int | None = None
    cantidad_bolson: int | None = None
    price: float | None = None
    score: float = 0.0


class ProductMatcher:
    CACHE_TTL = 300

    def __init__(
        self,
        product_provider=None,
        use_pgvector: bool = False,
        min_score: int = 55,
        scorer=None,
    ):
        self.product_provider = product_provider
        self.use_pgvector = use_pgvector or settings.pgvector_enabled
        self.min_score = min_score
        self.scorer = scorer or _hybrid_scorer
        self._cache: list[dict] = []
        self._cache_time: float = 0

    def _load_products(self) -> list[dict]:
        if not self.product_provider:
            return []
        now = time.time()
        if not self._cache or (now - self._cache_time) > self.CACHE_TTL:
            self._cache = self.product_provider()
            self._cache_time = now
        return self._cache

    def refresh_cache(self):
        self._cache = []
        self._cache_time = 0
        self._load_products()

    def search_suggestions(self, query: str, limit: int = 5) -> list[dict]:
        if not query:
            return []
        products = self._load_products()
        names = [p["name"] for p in products]
        results = process.extract(
            query, names, scorer=self.scorer, processor=_product_processor, limit=limit
        )
        suggestions = []
        for name, score, idx in results:
            if score >= self.min_score:
                p = products[idx]
                suggestions.append({
                    "name": name,
                    "product_id": p["id"],
                    "price": p.get("price"),
                    "score": score,
                })
        return suggestions

    def match(self, product_name: str) -> MatchResult | None:
        products = self._load_products()
        if not products or not product_name:
            return None

        names = [p["name"] for p in products]
        result = process.extractOne(
            product_name, names, scorer=self.scorer, processor=_product_processor
        )

        if result is None:
            return None

        best_name, score, idx = result
        if score < self.min_score:
            return None

        product = products[idx]
        return MatchResult(
            product_exacto=best_name,
            product_id=product["id"],
            cantidad_bolsita=product.get("qty_per_pouch"),
            cantidad_bolson=product.get("qty_per_bulk"),
            price=product.get("price"),
            score=score,
        )

    def match_batch(self, products: list[str]) -> list[MatchResult | None]:
        return [self.match(p) for p in products]


class TfidfMatcher:
    MIN_SCORE = 0.25

    def __init__(self, products: list[dict]):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        self.products = products
        self.min_score = self.MIN_SCORE
        self._cosine_similarity = cosine_similarity

        if not products:
            self.vectorizer = None
            self.product_vectors = None
            return

        names = [p["name"] for p in products]
        self.vectorizer = TfidfVectorizer(
            analyzer="char", ngram_range=(2, 4), lowercase=True
        )
        self.product_vectors = self.vectorizer.fit_transform(names)

    def match(self, product_name: str) -> MatchResult | None:
        if not self.products or not product_name:
            return None

        query_vec = self.vectorizer.transform([product_name])
        scores = self._cosine_similarity(query_vec, self.product_vectors)[0]
        best_idx = int(scores.argmax())
        best_score = float(scores[best_idx])

        if best_score < self.min_score:
            return None

        product = self.products[best_idx]
        return MatchResult(
            product_exacto=product["name"],
            product_id=product["id"],
            price=product.get("price"),
            score=round(best_score * 100, 1),
        )
