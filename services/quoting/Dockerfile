FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml .
RUN pip install --no-cache-dir "fastapi[standard]" "uvicorn[standard]" \
    "sqlalchemy[asyncio]" asyncpg alembic python-jose bcrypt \
    pydantic pydantic-settings httpx python-multipart slowapi redis \
    rapidfuzz openpyxl pandas openai

COPY . .

EXPOSE 8000

CMD ["uvicorn", "services.quoting.main:app", "--host", "0.0.0.0", "--port", "8000"]
