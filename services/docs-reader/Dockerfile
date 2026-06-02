FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
RUN pip install --no-cache-dir "fastapi[standard]" "uvicorn[standard]" \
    "sqlalchemy[asyncio]" asyncpg aiosqlite python-jose bcrypt \
    pydantic pydantic-settings httpx python-multipart pdfplumber openpyxl

COPY . .

# Create symlink so Python can import services.docs_reader
# (hyphens are not valid in Python module names)
RUN ln -sf /app/services/docs-reader /app/services/docs_reader

EXPOSE 8000

CMD ["uvicorn", "services.docs_reader.main:app", "--host", "0.0.0.0", "--port", "8000"]
