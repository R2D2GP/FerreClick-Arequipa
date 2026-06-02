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
            parts = line.split("\t", 1)
            if len(parts) == 2:
                qty_str, product = parts
                qty_str = qty_str.strip()
                product = product.strip()
                try:
                    qty = int(qty_str)
                except ValueError:
                    try:
                        qty = float(qty_str)
                    except ValueError:
                        qty = 0
                items.append({"cantidad": qty, "producto": product})

        return {"items": items, "metadata": metadata}
