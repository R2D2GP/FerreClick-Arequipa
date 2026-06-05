FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "fastapi[standard]" "uvicorn[standard]" \
    "sqlalchemy[asyncio]" asyncpg aiosqlite python-jose bcrypt \
    pydantic httpx python-multipart slowapi redis \
    rapidfuzz openpyxl pandas openai scikit-learn

COPY . .

ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "services.quoting.main:app", "--host", "0.0.0.0", "--port", "8000"]
