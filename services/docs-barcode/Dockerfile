FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
RUN pip install --no-cache-dir "fastapi[standard]" "uvicorn[standard]" \
    "sqlalchemy[asyncio]" asyncpg aiosqlite python-jose bcrypt \
    pydantic pydantic-settings httpx python-multipart \
    rapidfuzz openpyxl pdfplumber

COPY . .

# Create symlink so Python can import services.docs_barcode
# (hyphens are not valid in Python module names)
RUN ln -sf /app/services/docs-barcode /app/services/docs_barcode

EXPOSE 8006

CMD ["uvicorn", "services.docs_barcode.main:app", "--host", "0.0.0.0", "--port", "8006"]
