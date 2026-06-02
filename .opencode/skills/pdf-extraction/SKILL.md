---
name: pdf-extraction
description: Extracción y generación de PDFs/Excel para Ferre Click. Use cuando necesite extraer texto de PDFs (pdfplumber), OCR (Tesseract), generar PDFs (reportlab/fpdf2), o exportar a Excel (openpyxl). Incluye clasificación por patrones y detección de duplicados.
---

# pdf-extraction

Skill para procesamiento de documentos PDF y generación de reportes.

## Extracción de texto (PDFs digitales)
```python
import pdfplumber

def extract_text(pdf_path: str) -> str:
    with pdfplumber.open(pdf_path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    return text

def extract_tables(pdf_path: str) -> list:
    with pdfplumber.open(pdf_path) as pdf:
        tables = []
        for page in pdf.pages:
            tables.extend(page.extract_tables())
    return tables
```

## OCR (PDFs escaneados)
```python
import pytesseract
from pdf2image import convert_from_path

def ocr_pdf(pdf_path: str) -> str:
    images = convert_from_path(pdf_path)
    text = "\n".join(pytesseract.image_to_string(img) for img in images)
    return text
```

## Generación de PDFs con fpdf2
```python
from fpdf import FPDF

class ReportPDF(FPDF):
    def header(self):
        self.set_font("Arial", "B", 12)
        self.cell(0, 10, "Ferre Click - Reporte", align="C", ln=True)

    def add_table(self, headers: list, data: list):
        self.set_font("Arial", "B", 10)
        for header in headers:
            self.cell(40, 10, header, border=1)
        self.ln()
        self.set_font("Arial", "", 10)
        for row in data:
            for cell in row:
                self.cell(40, 10, str(cell), border=1)
            self.ln()
```

## Exportación a Excel con openpyxl
```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

def export_to_excel(data: list[dict], filename: str, plantilla: str = None):
    if plantilla:
        wb = load_workbook(plantilla)
    else:
        wb = Workbook()
        ws = wb.active
        headers = list(data[0].keys())
        ws.append(headers)
        for row in data:
            ws.append(list(row.values()))
    wb.save(filename)
```

## Detección de patrones
```python
import re

def extract_vendor(text: str) -> str:
    patterns = {
        "Gerencia": r"vendedor.*gerencia",
        "Sidney": r"vendedor.*sidney",
        "Carlos": r"vendedor.*carlos",
    }
    text_lower = text.lower()
    for vendor, pattern in patterns.items():
        if re.search(pattern, text_lower):
            return vendor
    return "Desconocido"
```

## Agentes que usan esta skill
- pdf
- backend

## Referencias
- `inicio/idea.md` (Lector PDFs, Código de Barra)
- `inicio/plans/02-guis-actuales.md` (diseño de reportes PDF)
