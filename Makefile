.PHONY: dev lint typecheck test build clean

dev:
	docker compose up --build -d

lint:
	ruff check .

lint-fix:
	ruff check --fix .

typecheck:
	mypy .

test:
	pytest --cov=services --cov-report=term-missing -v

test-auth:
	pytest services/auth/tests -v

build:
	docker compose build

clean:
	docker compose down -v
