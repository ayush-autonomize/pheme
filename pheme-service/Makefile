.PHONY: help install dev test clean docker-up docker-down migrate lint format docs uv-setup

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

# UV check
UV := $(shell command -v uv 2> /dev/null)

help: ## Show this help message
	@echo "${BLUE}Pheme Service - UV-Powered Commands${NC}"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "${GREEN}%-20s${NC} %s\n", $$1, $$2}'

uv-setup: ## Install UV package manager
	@echo "${BLUE}Installing UV...${NC}"
	@if [ -z "$(UV)" ]; then \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
		echo "${GREEN}✓ UV installed successfully${NC}"; \
		echo "${YELLOW}Please restart your shell or run: source $$HOME/.cargo/env${NC}"; \
	else \
		echo "${GREEN}✓ UV is already installed${NC}"; \
	fi

install: ## Install dependencies with UV
	@echo "${BLUE}Installing dependencies with UV...${NC}"
	@if [ -z "$(UV)" ]; then \
		echo "${RED}UV not found. Run 'make uv-setup' first${NC}"; \
		exit 1; \
	fi
	uv pip sync pyproject.toml
	uv pip install -e ".[dev,ai,monitoring]"
	@echo "${GREEN}✓ Dependencies installed${NC}"

dev: ## Run development server with UV
	@echo "${BLUE}Starting development server...${NC}"
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test: ## Run tests with coverage using UV
	@echo "${BLUE}Running tests...${NC}"
	uv run pytest --cov=app --cov-report=html --cov-report=term -xvs
	@echo "${GREEN}✓ Tests completed. Coverage report: htmlcov/index.html${NC}"

test-unit: ## Run unit tests only with UV
	@echo "${BLUE}Running unit tests...${NC}"
	uv run pytest tests/unit/ -xvs

test-integration: ## Run integration tests only with UV
	@echo "${BLUE}Running integration tests...${NC}"
	uv run pytest tests/integration/ -xvs

test-watch: ## Run tests in watch mode
	@echo "${BLUE}Running tests in watch mode...${NC}"
	uv run pytest-watch -- --cov=app --cov-report=term -x

clean: ## Clean up generated files
	@echo "${BLUE}Cleaning up...${NC}"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.pyd" -delete
	find . -type f -name ".coverage" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	rm -f uv.lock
	@echo "${GREEN}✓ Cleanup complete${NC}"

# Docker commands
docker-build: ## Build Docker images
	@echo "${BLUE}Building Docker images...${NC}"
	docker-compose build
	@echo "${GREEN}✓ Docker images built${NC}"

docker-up: ## Start all services with Docker Compose
	@echo "${BLUE}Starting Docker services...${NC}"
	docker-compose up -d
	@echo "${GREEN}✓ Services started${NC}"
	@echo "Services available at:"
	@echo "  - API: http://localhost:8000"
	@echo "  - Docs: http://localhost:8000/docs"
	@echo "  - Chat: http://localhost:8000/static/chat.html"
	@echo "  - Flower: http://localhost:5555"

docker-down: ## Stop all Docker services
	@echo "${BLUE}Stopping Docker services...${NC}"
	docker-compose down
	@echo "${GREEN}✓ Services stopped${NC}"

docker-logs: ## Show Docker logs
	docker-compose logs -f

docker-clean: ## Clean Docker volumes and images
	@echo "${YELLOW}Warning: This will delete all data!${NC}"
	@read -p "Are you sure? [y/N]: " confirm && [ "$$confirm" = "y" ] || exit 1
	docker-compose down -v
	docker system prune -f
	@echo "${GREEN}✓ Docker cleanup complete${NC}"

# Database commands
db-create: ## Create database
	@echo "${BLUE}Creating database...${NC}"
	createdb pheme_db || echo "Database may already exist"
	@echo "${GREEN}✓ Database ready${NC}"

db-migrate: ## Run database migrations
	@echo "${BLUE}Running migrations...${NC}"
	alembic upgrade head
	@echo "${GREEN}✓ Migrations applied${NC}"

db-rollback: ## Rollback last migration
	@echo "${BLUE}Rolling back last migration...${NC}"
	alembic downgrade -1
	@echo "${GREEN}✓ Rollback complete${NC}"

db-reset: ## Reset database (drop and recreate)
	@echo "${YELLOW}Warning: This will delete all data!${NC}"
	@read -p "Are you sure? [y/N]: " confirm && [ "$$confirm" = "y" ] || exit 1
	dropdb pheme_db --if-exists
	createdb pheme_db
	alembic upgrade head
	@echo "${GREEN}✓ Database reset complete${NC}"

# Celery commands with UV
celery-worker: ## Start Celery worker with UV
	@echo "${BLUE}Starting Celery worker...${NC}"
	uv run celery -A app.tasks.celery_app worker --loglevel=info

celery-beat: ## Start Celery beat with UV
	@echo "${BLUE}Starting Celery beat...${NC}"
	uv run celery -A app.tasks.celery_app beat --loglevel=info

celery-flower: ## Start Flower (Celery monitoring) with UV
	@echo "${BLUE}Starting Flower...${NC}"
	uv run celery -A app.tasks.celery_app flower

# Code quality with Ruff
lint: ## Run Ruff linter
	@echo "${BLUE}Running Ruff linter...${NC}"
	uv run ruff check app/ tests/
	uv run mypy app/
	@echo "${GREEN}✓ Linting complete${NC}"

lint-fix: ## Fix linting issues with Ruff
	@echo "${BLUE}Fixing linting issues...${NC}"
	uv run ruff check --fix app/ tests/
	@echo "${GREEN}✓ Linting issues fixed${NC}"

format: ## Format code with Ruff
	@echo "${BLUE}Formatting code with Ruff...${NC}"
	uv run ruff format app/ tests/
	@echo "${GREEN}✓ Code formatted${NC}"

format-check: ## Check code formatting without changes
	@echo "${BLUE}Checking code format...${NC}"
	uv run ruff format --check app/ tests/
	@echo "${GREEN}✓ Format check complete${NC}"

security: ## Run security checks
	@echo "${BLUE}Running security checks...${NC}"
	uv run bandit -r app/ -ll
	uv run pip-audit
	@echo "${GREEN}✓ Security checks complete${NC}"

pre-commit-install: ## Install pre-commit hooks
	@echo "${BLUE}Installing pre-commit hooks...${NC}"
	uv run pre-commit install --install-hooks
	uv run pre-commit install --hook-type commit-msg
	@echo "${GREEN}✓ Pre-commit hooks installed${NC}"

pre-commit-run: ## Run pre-commit on all files
	@echo "${BLUE}Running pre-commit checks...${NC}"
	uv run pre-commit run --all-files
	@echo "${GREEN}✓ Pre-commit checks complete${NC}"

pre-commit-update: ## Update pre-commit hooks
	@echo "${BLUE}Updating pre-commit hooks...${NC}"
	uv run pre-commit autoupdate
	@echo "${GREEN}✓ Pre-commit hooks updated${NC}"

# Documentation
docs: ## Generate API documentation
	@echo "${BLUE}Generating documentation...${NC}"
	python -m mkdocs build
	@echo "${GREEN}✓ Documentation built in site/${NC}"

docs-serve: ## Serve documentation locally
	@echo "${BLUE}Serving documentation...${NC}"
	python -m mkdocs serve

# Environment setup
env-setup: ## Setup environment from .env.example
	@echo "${BLUE}Setting up environment...${NC}"
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "${GREEN}✓ Created .env file from .env.example${NC}"; \
		echo "${YELLOW}Please update .env with your configuration${NC}"; \
	else \
		echo "${YELLOW}.env file already exists${NC}"; \
	fi

uv-sync: ## Sync dependencies with UV
	@echo "${BLUE}Syncing dependencies...${NC}"
	uv pip sync pyproject.toml
	@echo "${GREEN}✓ Dependencies synced${NC}"

uv-upgrade: ## Upgrade all dependencies
	@echo "${BLUE}Upgrading dependencies...${NC}"
	uv pip compile pyproject.toml --upgrade -o requirements.txt
	uv pip sync requirements.txt
	@echo "${GREEN}✓ Dependencies upgraded${NC}"

# Quick start commands
quickstart: uv-setup env-setup install pre-commit-install db-create db-migrate ## Quick setup for new developers
	@echo "${GREEN}✓ Pheme is ready to run!${NC}"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Update .env with your configuration"
	@echo "  2. Start Redis: redis-server"
	@echo "  3. Run: make dev"

check: lint format-check security test ## Run all checks (lint, format, security, tests)
	@echo "${GREEN}✓ All checks passed!${NC}"

ci: ## Run CI checks
	@echo "${BLUE}Running CI checks...${NC}"
	uv run ruff check app/ tests/
	uv run ruff format --check app/ tests/
	uv run mypy app/
	uv run bandit -r app/ -ll
	uv run pytest --cov=app --cov-fail-under=80
	@echo "${GREEN}✓ CI checks passed${NC}"

all-services: ## Start all services with UV (Redis, Celery, API)
	@echo "${BLUE}Starting all services...${NC}"
	@trap 'kill %1 %2 %3 %4' SIGINT; \
	redis-server & \
	uv run celery -A app.tasks.celery_app worker --loglevel=info & \
	uv run celery -A app.tasks.celery_app beat --loglevel=info & \
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Production commands
prod-build: ## Build for production
	@echo "${BLUE}Building for production...${NC}"
	pip install --upgrade pip
	pip install -r requirements.txt
	python -m compileall app/
	@echo "${GREEN}✓ Production build complete${NC}"

prod-run: ## Run in production mode with UV
	@echo "${BLUE}Starting production server...${NC}"
	uv run gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Monitoring
monitor: ## Show system monitoring dashboard
	@echo "${BLUE}System Status:${NC}"
	@echo ""
	@echo "API Health:"
	@curl -s http://localhost:8000/health | python -m json.tool || echo "  ${RED}✗ API not running${NC}"
	@echo ""
	@echo "Redis:"
	@redis-cli ping > /dev/null 2>&1 && echo "  ${GREEN}✓ Redis running${NC}" || echo "  ${RED}✗ Redis not running${NC}"
	@echo ""
	@echo "PostgreSQL:"
	@pg_isready > /dev/null 2>&1 && echo "  ${GREEN}✓ PostgreSQL running${NC}" || echo "  ${RED}✗ PostgreSQL not running${NC}"

# Git hooks
git-hooks: ## Install git hooks
	@echo "${BLUE}Installing git hooks...${NC}"
	pre-commit install
	@echo "${GREEN}✓ Git hooks installed${NC}"

# Version management
version: ## Show current version
	@grep version pyproject.toml | head -1 | cut -d'"' -f2

bump-patch: ## Bump patch version
	@echo "${BLUE}Bumping patch version...${NC}"
	bumpversion patch

bump-minor: ## Bump minor version
	@echo "${BLUE}Bumping minor version...${NC}"
	bumpversion minor

bump-major: ## Bump major version
	@echo "${BLUE}Bumping major version...${NC}"
	bumpversion major