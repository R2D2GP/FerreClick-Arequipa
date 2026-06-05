import asyncio
import hashlib
import json

from services.shared.config import settings


class LLMError(Exception):
    pass


class CostTracker:
    MODEL_PRICES = {
        "gpt-4o-mini": {"input": 0.150 / 1_000_000, "output": 0.600 / 1_000_000},
    }

    def __init__(self, model: str = "gpt-4o-mini"):
        self.model = model
        self.input_tokens = 0
        self.output_tokens = 0
        self.cache_hits = 0
        self.cache_misses = 0

    def track_input(self, count: int):
        self.input_tokens += count

    def track_output(self, count: int):
        self.output_tokens += count

    def track_cache_hit(self):
        self.cache_hits += 1

    def track_cache_miss(self):
        self.cache_misses += 1

    def get_total_cost(self) -> float:
        prices = self.MODEL_PRICES.get(self.model, self.MODEL_PRICES["gpt-4o-mini"])
        return (self.input_tokens * prices["input"]) + (self.output_tokens * prices["output"])

    def get_estimated_savings(self) -> float:
        if self.cache_hits == 0:
            return 0
        avg_cost_per_call = self.get_total_cost() / max(self.cache_misses, 1)
        return avg_cost_per_call * self.cache_hits

    def reset(self):
        self.input_tokens = 0
        self.output_tokens = 0
        self.cache_hits = 0
        self.cache_misses = 0

    def summary(self) -> dict:
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_cost": round(self.get_total_cost(), 6),
            "estimated_savings": round(self.get_estimated_savings(), 6),
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
        }


class LLMClient:
    def __init__(
        self,
        api_key: str = "",
        model: str = "gpt-4o-mini",
        timeout: int = 30,
        max_retries: int = 3,
        cache_size: int = 128,
    ):
        self.api_key = api_key or settings.openai_api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.cache_size = cache_size
        self._client = None
        self.cost_tracker = CostTracker(model=model)
        self._cache: dict[str, str] = {}
        self._cache_order: list[str] = []

    def _get_client(self):
        if self._client is None:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=self.api_key, timeout=self.timeout)
        return self._client

    @property
    def api_key_available(self) -> bool:
        return bool(self.api_key)

    def _count_tokens(self, messages: list[dict]) -> int:
        text = json.dumps(messages, ensure_ascii=False)
        return len(text) // 4

    def _cache_key(self, messages: list[dict]) -> str:
        raw = json.dumps(messages, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()

    async def chat(
        self,
        messages: list[dict],
        temperature: float = 0.1,
        use_cache: bool = True,
    ) -> str:
        if use_cache:
            key = self._cache_key(messages)
            cached = self._cache.get(key)
            if cached is not None:
                self.cost_tracker.track_cache_hit()
                return cached
            self.cost_tracker.track_cache_miss()
        else:
            key = self._cache_key(messages)

        input_tokens = self._count_tokens(messages)
        self.cost_tracker.track_input(input_tokens)

        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = await self._get_client().chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                )
                content = response.choices[0].message.content or ""
                output_tokens = 0
                if response.usage:
                    output_tokens = response.usage.completion_tokens or 0
                self.cost_tracker.track_output(output_tokens)

                if use_cache:
                    self._cache[key] = content
                    self._cache_order.append(key)
                    if len(self._cache) > self.cache_size:
                        oldest = self._cache_order.pop(0)
                        self._cache.pop(oldest, None)

                return content

            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    delay = 1.0 * (2 ** attempt)
                    await asyncio.sleep(delay)
                    continue

        raise LLMError(f"LLM call failed after {self.max_retries} retries: {last_error}")

    def clear_cache(self):
        self._cache.clear()
        self._cache_order.clear()
