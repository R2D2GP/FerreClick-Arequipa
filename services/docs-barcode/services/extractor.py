import re


class InvoiceExtractor:
    """Extracts product lines from supplier invoice PDFs.

    Handles two PDF layouts:
      - Legacy: ``<qty> <product_name> <optional_price_at_end>``
      - Reversed (common in two‑column notas de entrega):
        ``<product_name> <unit_price> <total_price> <qty>``
    """

    # Pattern: qty (int/float) + product name + optional price at end
    PRODUCT_LINE_RE = re.compile(
        r"^\s*(\d+(?:[.,]\d+)?)\s+(.+?)\s*$",
        re.MULTILINE,
    )

    # Price at the end of a line
    PRICE_AT_END_RE = re.compile(
        r"\b(\d+(?:[.,]\d{2}))\s*$"
    )

    # Reversed format: product_name unit_price total_price quantity
    # The product name is everything before the last 3 numeric tokens
    REVERSED_LINE_RE = re.compile(
        r"^\s*(.+?)\s+"
        r"(\d+(?:\s*[.,]\s*\d+)?(?:[.,]\d{2})?)\s+"
        r"(\d+(?:\s*[.,]\s*\d+)?(?:[.,]\d{2})?)\s+"
        r"(\d+)\s*$",
        re.MULTILINE,
    )

    def extract_text(self, filepath: str) -> str:
        """Extract raw text from a PDF file using pdfplumber."""
        import pdfplumber

        text_parts: list[str] = []
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n".join(text_parts)

    def _extract_left_column_text(self, filepath: str) -> str:
        """Extract only the left column of a two‑column PDF using word bounding boxes.

        This avoids duplicate content found in supplier notas de entrega
        that print the same data side‑by‑side.
        """
        import pdfplumber

        lines: list[str] = []
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                mid_x = page.width / 2
                words = sorted(
                    [w for w in page.extract_words() if w["x0"] < mid_x],
                    key=lambda w: (w["top"], w["x0"]),
                )
                # Group words into lines by vertical position
                line_buf: list[str] = []
                last_top: float | None = None
                for w in words:
                    top = round(w["top"], 0)
                    if last_top is not None and abs(top - last_top) > 5:
                        lines.append(" ".join(line_buf))
                        line_buf = []
                    line_buf.append(w["text"])
                    last_top = top
                if line_buf:
                    lines.append(" ".join(line_buf))
        return "\n".join(lines)

    def _is_price(self, token: str) -> bool:
        """Check if a token looks like a price (decimal with 0‑2 fractional digits)."""
        cleaned = token.replace(",", "").replace(" ", "").replace("\u00a0", "")
        if re.match(r"^\d+(?:\.\d{1,2})?$", cleaned):
            return True
        # Handle thousand‑separated numbers like 1,002.00
        if re.match(r"^\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})$", token):
            return True
        return False

    def _parse_reversed_line(self, tokens: list[str]) -> dict | None:
        """Parse a line in reversed format: product_name unit_price total_price qty.

        Tokens are consumed from the end:
          - last token → quantity (integer)
          - second‑last → total price
          - third‑last → unit price
          - everything before → product name
        """
        if len(tokens) < 4:
            return None

        try:
            quantity = int(tokens[-1])
        except ValueError:
            return None

        total_raw = tokens[-2]
        unit_raw = tokens[-3]

        if not self._is_price(total_raw) or not self._is_price(unit_raw):
            return None

        price = float(unit_raw.replace(",", "").replace(" ", ""))

        product_name = self.clean_product_name(" ".join(tokens[:-3]))

        if not product_name or self._is_metadata_line(product_name):
            return None

        if len(product_name) < 3:
            return None

        if not self._is_probable_product(product_name, float(quantity)):
            return None

        return {
            "raw_line": " ".join(tokens),
            "quantity": float(quantity),
            "product_name": product_name,
            "price": price,
        }

    def _parse_legacy_line(self, match) -> dict | None:
        """Parse a line in legacy format: qty product_name [price_at_end]."""
        raw_qty = match.group(1).replace(",", ".")
        product_text = match.group(2).strip()

        try:
            quantity = float(raw_qty)
        except ValueError:
            return None

        if not product_text:
            return None

        if self._is_metadata_line(product_text):
            return None

        if len(product_text) < 3:
            return None

        if not self._is_probable_product(product_text, quantity):
            return None

        price = self._extract_price(product_text)
        if price is not None:
            product_text = self.PRICE_AT_END_RE.sub("", product_text).strip()

        product_name = self.clean_product_name(product_text)

        if not product_name:
            return None

        return {
            "raw_line": match.group(0).strip(),
            "quantity": quantity,
            "product_name": product_name,
            "price": price,
        }

    def extract_product_lines(self, text: str) -> list[dict]:
        """Extract product lines from raw invoice text.

        Tries legacy format first (qty at start), then reversed format
        (qty at end).  Returns a list of dicts with keys:
        raw_line, quantity, product_name, price.
        """
        lines: list[dict] = []
        seen_names: set[str] = set()

        # ── Phase 1: legacy format ────────────────────────────────────
        for match in self.PRODUCT_LINE_RE.finditer(text):
            parsed = self._parse_legacy_line(match)
            if parsed and parsed["product_name"] not in seen_names:
                seen_names.add(parsed["product_name"])
                lines.append(parsed)

        # ── Phase 2: reversed format for unmatched lines ──────────────
        covered_spans = {m.span() for m in self.PRODUCT_LINE_RE.finditer(text)}
        for match in self.REVERSED_LINE_RE.finditer(text):
            if match.span() in covered_spans:
                continue  # already parsed by legacy
            tokens = match.group(0).strip().split()
            parsed = self._parse_reversed_line(tokens)
            if parsed and parsed["product_name"] not in seen_names:
                seen_names.add(parsed["product_name"])
                lines.append(parsed)

        return lines

    def _is_metadata_line(self, text: str) -> bool:
        """Check if a line is likely metadata (not a product line)."""
        metadata_keywords = {
            "TOTAL", "SUBTOTAL", "IGV", "RUC", "FECHA", "FACTURA",
            "BOLETA", "GUIA", "REMISION", "DIRECCION", "TELEFONO",
            "PAGINA", "VENDEDOR", "CLIENTE", "CANTIDAD", "DESCRIPCION",
            "PRECIO", "IMPORTE", "CODIGO", "PEDIDO", "NOTA",
        }
        upper = text.upper().strip()
        if upper in metadata_keywords:
            return True
        if text.isupper() and len(text.split()) <= 3:
            return True
        # Check for known non-product patterns in header/footer
        non_product_patterns = [
            r"\bRUC\b", r"\bTEL[EÉ]FONO\b", r"\bDIRECCI[OÓ]N\b",
            r"\bSE[ÑN]OR\(ES\)\b", r"\bCONDICIONES\s+DE\s+PAGO\b",
            r"\bDOCUMENTO\b", r"\*+\d+\*+",
            r"\bC[ÓO]DIGO\s+VENDEDOR\b",
        ]
        for pat in non_product_patterns:
            if re.search(pat, text, re.IGNORECASE):
                return True
        return False

    @staticmethod
    def _is_probable_product(name: str, quantity: float) -> bool:
        """Heuristic filter: skip unreasonably large quantities or
        product names with no alphabetic characters."""
        # Phone numbers / RUCs are way larger than any real product qty
        if quantity > 2000:
            return False
        if not re.search(r"[A-Za-z\u00e0-\u00fc]", name):
            return False
        return True

    def _extract_price(self, text: str) -> float | None:
        """Extract a price value at the end of a product line."""
        match = self.PRICE_AT_END_RE.search(text)
        if match:
            try:
                return float(match.group(1).replace(",", "."))
            except ValueError:
                return None
        return None

    def clean_product_name(self, name: str) -> str:
        """Remove prices from product name text, normalize whitespace."""
        name = re.sub(r"\([^)]*\d+[.,]\d+[^)]*\)", "", name)
        name = re.sub(r"\bS/?\s*\d+[.,]\d+\b", "", name)
        name = re.sub(r"\s+", " ", name).strip()
        return name

    def process_invoice(self, filepath: str) -> list[dict]:
        """Run the full extraction pipeline on an invoice PDF.

        Uses bounding‑box left‑column extraction for two‑column layouts,
        falling back to plain pdfplumber text extraction.

        Args:
            filepath: Path to the PDF file.

        Returns:
            List of extracted product line dicts.
        """
        text = self._extract_left_column_text(filepath)
        if not text.strip():
            text = self.extract_text(filepath)
        if not text.strip():
            return []
        return self.extract_product_lines(text)
