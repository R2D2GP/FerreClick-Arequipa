import re

from services.docs_reader.schemas.document import VendorInfo


class PDFExtractor:
    """Extracts structured data from PDF note documents."""

    def extract_text(self, filepath: str) -> str:
        """Extract text from a PDF file using pdfplumber."""
        import pdfplumber

        text_parts: list[str] = []
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n".join(text_parts)

    def extract_vendor_code(self, text: str) -> str | None:
        """Extract numeric vendor code from 'Código vendedor: N' line."""
        patterns = [
            r"Código\s*vendedor\s*:?\s*(\d+)",
            r"Codigo\s*vendedor\s*:?\s*(\d+)",
            r"codigo\s+vendedor\s*:?\s*(\d+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return None

    def extract_vendor(self, text: str) -> VendorInfo | None:
        """Legacy name-based vendor detection (used by tests and as fallback)."""
        patterns: dict[str, str] = {
            "Gerencia": "GER",
            "Sidney": "SID",
            "Carlos": "CAR",
            "Fabricio": "FAB",
            "Aracely": "ARA",
            "Margarita": "MAR",
        }
        for pattern, code in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                name = match.group(0).capitalize()
                return VendorInfo(code=code, name=name, zone="Arequipa")
        return None

    KNOWN_CODES: set[str] = {"GER", "SID", "CAR", "FAB", "ARA", "MAR"}

    def detect_zone(self, vendor_code: str) -> str | None:
        """Return the zone for a known vendor code, or None if unknown."""
        return "Arequipa" if vendor_code in self.KNOWN_CODES else None

    FALLBACK_BY_CODE: dict[str, tuple[str, str, str]] = {
        "1": ("SID", "Sidney", "Arequipa"),
        "2": ("CAR", "Carlos", "Arequipa"),
        "3": ("FAB", "Fabricio", "Arequipa"),
        "4": ("ARA", "Aracely", "Arequipa"),
    }

    def resolve_vendor(
        self, text: str, vendor_map: dict[str, dict] | None = None
    ) -> VendorInfo | None:
        """Detect vendor: first by numeric code, then by name patterns."""
        vendor_map = vendor_map or {}

        # 1. Try numeric code from PDF
        code = self.extract_vendor_code(text)
        if code:
            if code in vendor_map:
                v = vendor_map[code]
                sc = self.FALLBACK_BY_CODE.get(code, (code,))[0]
                return VendorInfo(code=sc, name=v["name"], zone=v.get("zone"))
            if code in self.FALLBACK_BY_CODE:
                cid, name, zone = self.FALLBACK_BY_CODE[code]
                return VendorInfo(code=cid, name=name, zone=zone)

        # 2. Fall back to name-based detection (with vendor_map enrich if available)
        result = self.extract_vendor(text)
        if result and result.code in vendor_map:
            v = vendor_map[result.code]
            return VendorInfo(code=result.code, name=v["name"], zone=v.get("zone") or "Arequipa")
        return result

    def extract_client(self, text: str) -> str | None:
        """Find client name after 'Cliente:', 'Señor(es):' or similar labels."""
        patterns = [
            r"Cliente\s*:?\s*(.+?)(?:\s+(?:Tel[ée]fono|Direcci[óo]n|RUC:)|\n|$)",
            r"Cliente\s+([A-ZÁÉÍÓÚÑ\s]+)",
            r"Señor\(es\)\s*:?\s*(.+?)(?:\s+(?:Tel[ée]fono|Direcci[óo]n|RUC:)|\n|$)",
            r"Sr\(a\)\.?\s*:?\s*(.+?)(?:\s+(?:Tel[ée]fono|Direcci[óo]n|RUC:)|\n|$)",
            r"Señor\(a\)\s*:?\s*(.+?)(?:\s+(?:Tel[ée]fono|Direcci[óo]n|RUC:)|\n|$)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                client = match.group(1).strip().rstrip(":")
                if client and len(client) > 2:
                    return client
        return None

    def extract_total(self, text: str) -> float | None:
        """Find total amount. Looks for 'Total:', 'Importe:' or 'Monto:' labels."""
        patterns = [
            r"Total[^\S\n]*:?[^\S\n]*S?/?\.?[^\S\n]*([\d,]+\.?\d*)",
            r"TOTAL[^\S\n]*:?[^\S\n]*S?/?\.?[^\S\n]*([\d,]+\.?\d*)",
            r"Importe[^\S\n]*:?[^\S\n]*S?/?\.?[^\S\n]*([\d,]+\.?\d*)",
            r"Monto[^\S\n]*:?[^\S\n]*S?/?\.?[^\S\n]*([\d,]+\.?\d*)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    raw = match.group(1).replace(",", "")
                    return float(raw)
                except (ValueError, IndexError):
                    continue
        return None

    def extract_date(self, text: str) -> str | None:
        """Find date patterns like dd/mm/yyyy with optional spaces around slashes."""
        patterns = [
            (r"Fecha\s*:?\s*(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})", "/"),
            (r"\b(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})\b", "/"),
            (r"\b(\d{4})-(\d{2})-(\d{2})\b", "-"),
            (r"\b(\d{1,2})-(\d{1,2})-(\d{4})\b", "-"),
        ]
        for pattern, sep in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                return f"{groups[0]}{sep}{groups[1]}{sep}{groups[2]}"
        return None

    def extract_note_number(self, text: str) -> str | None:
        """Find note number. Looks for 'N°', 'Nota N°' or similar."""
        patterns = [
            r"Nota\s*N°?\s*:?\s*([\d\-]+)",
            r"N°?\s*Nota\s*:?\s*([\d\-]+)",
            r"NOTA\s*N°?\s*:?\s*([\d\-]+)",
            r"Número\s*:?\s*([\d\-]{4,})",
            r"N[°º]\s*:?\s*(\d{4,})",
            r"(?:^|\n)\s*N°?\s*:?\s*([\d\-]{4,})",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    def extract_address(self, text: str) -> str | None:
        """Find address patterns in the text."""
        _stop = r"(?:RUC:|Direcci[óo]n|Tel[ée]fono|Ciudad|Departamento|Distrito|Provincia)"
        patterns = [
            rf"Direcci[óo]n\s*:?\s*(.+?)(?:\s+{_stop}|\n|$)",
            rf"Direc\.?\s*:?\s*(.+?)(?:\s+{_stop}|\n|$)",
            rf"Dir\.?\s*:?\s*(.+?)(?:\s+{_stop}|\n|$)",
            rf"Domicilio\s*:?\s*(.+?)(?:\s+{_stop}|\n|$)",
            rf"Ubicaci[óo]n\s*:?\s*(.+?)(?:\s+{_stop}|\n|$)",
            rf"Lugar\s*:?\s*(.+?)(?:\s+{_stop}|\n|$)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                addr = match.group(1).strip().rstrip(":")
                if addr and len(addr) > 5:
                    return addr
        return None

    def process_text(self, text: str, vendor_map: dict[str, dict] | None = None) -> dict:
        """Run all extractors on raw text and return structured data."""
        vendor = self.resolve_vendor(text, vendor_map)
        client_name = self.extract_client(text)
        total = self.extract_total(text)
        date = self.extract_date(text)
        note_number = self.extract_note_number(text)
        address = self.extract_address(text)

        zone = None
        if vendor:
            zone = vendor.zone or self._fallback_zone(vendor.code)

        return {
            "extracted_text": text,
            "vendor": vendor.name if vendor else None,
            "vendor_code": vendor.code if vendor else None,
            "client_name": client_name,
            "total": total,
            "date": date,
            "address": address,
            "zone": zone,
            "note_number": note_number,
        }

    def process_document(self, filepath: str, vendor_map: dict[str, dict] | None = None) -> dict:
        """Run all extractors on a PDF file and return structured data."""
        text = self.extract_text(filepath)
        return self.process_text(text, vendor_map)

    def _fallback_zone(self, vendor_code: str) -> str | None:
        return None
