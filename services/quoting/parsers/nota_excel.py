import re


class NotaExcelParser:
    def parse(self, text: str) -> dict:
        lines = text.strip().split("\n")
        metadata = {}
        items_text = []
        in_metadata = True

        for line in lines:
            stripped = line.strip()
            if in_metadata:
                meta_match = re.match(r"^\*([^*]+)\*:\s*(.+)$", stripped)
                if meta_match:
                    key = meta_match.group(1).strip().lower()
                    value = meta_match.group(2).strip()
                    if "se\u00f1or" in key or "cliente" in key:
                        metadata["cliente"] = value
                    elif "vendedor" in key:
                        metadata["vendedor"] = value
                    elif "condicion" in key or "condiciones" in key or "pago" in key:
                        metadata["cond_pago"] = value
                    elif "fecha" in key:
                        metadata["fecha"] = value
                    continue
                if not stripped:
                    in_metadata = False
                    continue
                if ":" not in stripped:
                    in_metadata = False
                    items_text.append(stripped)
                    continue

            if stripped:
                items_text.append(stripped)

        items = []
        for line in items_text:
            item = self._parse_item_line(line)
            if item:
                items.append(item)

        return {"items": items, "metadata": metadata}

    def _parse_item_line(self, line: str) -> dict | None:
        parts = line.split("\t", 1)
        if len(parts) == 2:
            return self._make_item(parts[0], parts[1])

        pipe_parts = [p.strip() for p in line.split("|") if p.strip()]
        if len(pipe_parts) >= 2:
            try:
                float(pipe_parts[0])
                return self._make_item(pipe_parts[0], " | ".join(pipe_parts[1:]))
            except ValueError:
                pass

        num_match = re.match(r"^(\d+(?:\.\d+)?)\s+(.+)$", line)
        if num_match:
            return self._make_item(num_match.group(1), num_match.group(2))

        text = line.strip()
        if text:
            return self._make_item("1", text)

        return None

    @staticmethod
    def _make_item(qty_str: str, product: str) -> dict:
        qty_str = qty_str.strip()
        product = product.strip()
        try:
            qty = int(qty_str)
        except ValueError:
            try:
                qty = float(qty_str)
            except ValueError:
                qty = 0
        return {"cantidad": qty, "producto": product}
