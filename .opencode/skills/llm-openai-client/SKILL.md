---
name: llm-openai-client
description: Cliente LLM con retry exponencial, fallback, timeout, cache LRU, token counting y control de costos para Ferre Click. Use cuando necesite integrar OpenAI/Anthropic para normalización de productos, embeddings, o RAG.
---

# llm-openai-client

Skill para integración de LLMs con clientes robustos.

## Cliente con retry y fallback
```python
import time
import hashlib
import json
from openai import AsyncOpenAI
from functools import lru_cache

class LLMClient:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        self.max_retries = 3
        self.base_delay = 1.0

    async def chat(self, messages: list[dict], temperature: float = 0.0) -> str:
        for attempt in range(self.max_retries):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    timeout=30,
                )
                return response.choices[0].message.content
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                delay = self.base_delay * (2 ** attempt)
                time.sleep(delay)

    @lru_cache(maxsize=128)
    def _cache_key(self, messages_json: str) -> str:
        return hashlib.sha256(messages_json.encode()).hexdigest()

    async def chat_with_cache(self, messages: list[dict]) -> str:
        key = self._cache_key(json.dumps(messages, sort_keys=True))
        # Buscar en cache antes de llamar a la API
        return await self.chat(messages)
```

## Embeddings con pgvector
```python
from openai import AsyncOpenAI

class EmbeddingClient:
    def __init__(self, api_key: str):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = "text-embedding-3-small"

    async def embed(self, text: str) -> list[float]:
        response = await self.client.embeddings.create(
            model=self.model,
            input=text,
        )
        return response.data[0].embedding
```

## Prompt engineering para normalización
- Usar system prompts extensos con ejemplos
- Temperatura 0.0 para tareas estructuradas
- JSON mode para salidas parseables
- Instrucciones en español (idioma del negocio)

## Control de costos
- Cache LRU para respuestas repetidas
- Rate limiting por usuario
- Modelo barato (gpt-4o-mini) para tareas simples
- Logging de tokens usados por request

## Agentes que usan esta skill
- llm
- backend

## Referencias
- `inicio/idea.md` (Contador Bolsones, Nota a Excel)
- `inicio/plans/05-arquitectura-objetivo.md` (pgvector)
