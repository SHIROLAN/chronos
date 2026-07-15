.PHONY: up down restart logs test lint seed benchmark backup clean docs shell api-help

up:
	docker compose up --build -d

down:
	docker compose down

restart: down up

logs:
	docker compose logs -f

test:
	uv run pytest -v --tb=short

lint:
	ruff check .
	ruff format --check .

lint-fix:
	ruff check --fix .
	ruff format .

seed:
	uv run python scripts/seed_data.py

benchmark:
	uv run python scripts/benchmark.py

backup:
	uv run python scripts/backup_mongo.py

backup-cleanup:
	uv run python scripts/backup_mongo.py --cleanup

restore:
	uv run python scripts/restore_mongo.py --backup-path $(path)

docs:
	cd docs && python -m http.server 9000

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .ruff_cache .mypy_cache

shell:
	docker compose exec api bash

api-logs:
	docker compose logs -f api

frontend:
	cd frontend && npm install && npm run dev

install:
	uv sync
	uv sync --extra dev
	cd frontend && npm install
