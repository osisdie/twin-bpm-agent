.PHONY: help setup dev down build test lint format seed logs clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

setup: ## First-time setup: copy .env, build images, seed data
	@test -f .env || cp .env.example .env
	docker compose build
	docker compose up -d
	@echo "Waiting for services to start..."
	@sleep 8
	docker compose exec agents python -m data.seed.seed_data
	@echo "Setup complete! Visit http://localhost:4873"

dev: ## Start all services in development mode
	docker compose up -d

down: ## Stop all services
	docker compose down

build: ## Rebuild all Docker images
	docker compose build

test: ## Run backend pytest suite
	cd backend && python -m pytest tests/ -v --tb=short

lint: ## Run ruff linter on backend
	cd backend && python -m ruff check app/ tests/

format: ## Format backend code with ruff
	cd backend && python -m ruff format app/ tests/

seed: ## Re-seed the database (drops existing data)
	docker compose exec agents python -m data.seed.seed_data

logs: ## Tail logs from all services
	docker compose logs -f --tail=50

logs-backend: ## Tail backend logs only
	docker compose logs -f --tail=100 backend

clean: ## Stop services and remove volumes
	docker compose down -v
	rm -rf backend/__pycache__ backend/tests/__pycache__ backend/.pytest_cache
	rm -f backend/test.db
