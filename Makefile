.PHONY: install dev api web seed train check test build up down logs

install:
	uv sync --extra dev
	cd frontend && npm ci

dev:
	uv run uvicorn astra_arena.main:app --reload --port 8000

web:
	cd frontend && npm run dev

seed:
	uv run python -m astra_arena.commands.seed

train:
	uv run python -m astra_arena.commands.train

test:
	uv run pytest
	cd frontend && npm test

check:
	uv run ruff format --check .
	uv run ruff check .
	uv run mypy backend
	uv run pytest --cov=astra_arena --cov-report=term-missing --cov-fail-under=80
	cd frontend && npm run check

build:
	uv build
	cd frontend && npm run build

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f api worker web
