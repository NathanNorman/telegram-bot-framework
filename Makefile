# Telegram Bot Framework - Common Commands
# Run `make` or `make help` to see available commands

.PHONY: help dev start check validate lint typecheck test deploy setup new-bot docker-build install install-dev

# Default target
help:
	@echo "Telegram Bot Framework"
	@echo ""
	@echo "Setup:"
	@echo "  make install      - Install runtime dependencies"
	@echo "  make install-dev  - Install runtime + dev dependencies (for testing)"
	@echo ""
	@echo "Development:"
	@echo "  make dev          - Run bot locally (alias for start)"
	@echo "  make start        - Run bot locally with Keychain credentials"
	@echo "  make check        - Check that all credentials exist"
	@echo "  make validate     - Validate credentials actually work"
	@echo ""
	@echo "Code Quality:"
	@echo "  make lint         - Run ruff linter"
	@echo "  make typecheck    - Run mypy type checker"
	@echo "  make test         - Run tests"
	@echo "  make fmt          - Format code with ruff"
	@echo ""
	@echo "Deployment:"
	@echo "  make setup        - Push credentials to Fly.io"
	@echo "  make deploy       - Deploy to Fly.io"
	@echo "  make docker-build - Test Docker build locally"
	@echo ""
	@echo "Scaffolding:"
	@echo "  make new-bot      - Create a new bot from this template"

# ─────────────────────────────────────────────────────────────
# Setup
# ─────────────────────────────────────────────────────────────

install:
	uv sync

install-dev:
	uv sync --extra dev

# ─────────────────────────────────────────────────────────────
# Development
# ─────────────────────────────────────────────────────────────

dev: start

start:
	@./scripts/credentials.sh start

check:
	@./scripts/credentials.sh check

validate:
	@./scripts/credentials.sh validate

# ─────────────────────────────────────────────────────────────
# Code Quality
# ─────────────────────────────────────────────────────────────

lint:
	uv run ruff check src/

fmt:
	uv run ruff format src/

typecheck:
	uv run mypy src/

test:
	uv run pytest tests/

# ─────────────────────────────────────────────────────────────
# Deployment
# ─────────────────────────────────────────────────────────────

setup:
	@./scripts/credentials.sh fly-setup

deploy:
	@./scripts/credentials.sh deploy

docker-build:
	docker build -t telegram-bot-test .
	@echo "✓ Docker build successful"

# ─────────────────────────────────────────────────────────────
# Scaffolding
# ─────────────────────────────────────────────────────────────

new-bot:
	@./scripts/new-bot.sh
