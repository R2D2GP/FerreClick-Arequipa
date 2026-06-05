import os
import re

from services.quoting.llm.client import LLMClient

PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "prompts",
    "normalizacion-ips.md",
)


class Normalizer:
    PARSE_PATTERN = re.compile(r"(.+?)\s*(?:->|→|\.\.\.|…)\s*(\d+)\s*([A-Za-zÁÉÍÓÚÑ\s]*)", re.UNICODE)

    def __init__(self, llm_client: LLMClient, prompt_path: str = PROMPT_PATH):
        self.llm_client = llm_client
        self.prompt_path = prompt_path
        self._prompt: str | None = None

    def load_prompt(self) -> str:
        if self._prompt is None:
            with open(self.prompt_path, encoding="utf-8") as f:
                self._prompt = f.read()
        return self._prompt

    def get_prompt_hash(self) -> str:
        import hashlib
        content = self.load_prompt()
        return hashlib.md5(content.encode()).hexdigest()

    def _parse_input_line(self, line: str) -> dict | None:
        line = line.strip()
        if not line:
            return None

        match = self.PARSE_PATTERN.match(line)
        if match:
            return {
                "producto": match.group(1).strip(),
                "cantidad": int(match.group(2)),
                "unidad": match.group(3).strip().upper(),
            }

        return {
            "producto": line,
            "cantidad": 1,
            "unidad": "BOLSÓN",
        }

    def _parse_input_simple(self, text: str) -> list[dict]:
        results = []
        for line in text.strip().split("\n"):
            item = self._parse_input_line(line)
            if item:
                results.append(item)
        return results

    async def normalize(self, text: str) -> list[dict]:
        if not text or not text.strip():
            raise ValueError("El texto del pedido no puede estar vacío")

        if self.llm_client.api_key_available:
            prompt = self.load_prompt()
            messages = [
                {"role": "system", "content": prompt},
                {"role": "user", "content": text},
            ]
            raw_response = await self.llm_client.chat(messages, temperature=0.1)
            results = self._parse_response(raw_response)
            if results:
                return results

        from services.quoting.parsers.nota_excel import NotaExcelParser

        parser = NotaExcelParser()
        parsed = parser.parse(text)
        items = parsed.get("items", [])
        if items:
            return [
                {"producto": i["producto"], "cantidad": i["cantidad"], "unidad": "UNIDAD"}
                for i in items
            ]

        results = self._parse_response(text)
        if results:
            return results

        results = self._parse_input_simple(text)
        if results:
            return results

        raise ValueError(
            "No se pudo parsear el texto. "
            "Usá el formato: Producto → cantidad UNIDAD "
            "o escribí un producto por línea"
        )

    def _parse_response(self, raw: str) -> list[dict]:
        results = []
        for line in raw.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            match = self.PARSE_PATTERN.match(line)
            if match:
                results.append({
                    "producto": match.group(1).strip(),
                    "cantidad": int(match.group(2)),
                    "unidad": match.group(3).strip().upper(),
                })
        return results
