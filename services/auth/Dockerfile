FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir "fastapi[standard]" "uvicorn[standard]" \
    "sqlalchemy[asyncio]" asyncpg aiosqlite python-jose passlib bcrypt \
    pydantic httpx python-multipart slowapi redis

COPY . .

ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "services.auth.main:app", "--host", "0.0.0.0", "--port", "8000"]
