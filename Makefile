# Common commands of L'Orchidée. See README.md.
#
# make.ps1 has the same targets for Windows (PowerShell): change both together
# (docs/decisions/0002-windows-powershell.md).
#
# Backend commands run in the api container by default, so no local Python is needed.
# The CI runs them natively with uv by overriding BACKEND_RUN:
#   make lint-back BACKEND_RUN="cd backend && uv run --frozen"

.DEFAULT_GOAL := help

COMPOSE := docker compose --env-file .env -f infra/docker-compose.dev.yml
BACKEND_RUN ?= $(COMPOSE) run --rm api
FRONTEND := npm --prefix frontend

# Containers write files in the mounted code with the host user id.
export HOST_UID := $(shell id -u)
export HOST_GID := $(shell id -g)

.PHONY: help check-env setup install dev down logs \
	lint lint-back lint-front format format-back format-front \
	test test-back test-front schema audit fix-generated redo-migrations hooks

help: ## Show available commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-16s %s\n", $$1, $$2}'

check-env:
	@test -f .env || { echo "Missing .env file: run 'cp .env.example .env' (see README.md)."; exit 1; }

frontend/node_modules: frontend/package-lock.json
	$(FRONTEND) ci
	@touch $@

setup: ## Install the prerequisites (Docker, Node via nvm, pre-commit), then run make install
	bash infra/scripts/setup.sh

install: check-env frontend/node_modules hooks ## Build the images, install front-end dependencies and Git hooks
	$(COMPOSE) build

hooks: ## Install the Git hooks (pre-commit and pre-push, secret detection included)
	@command -v pre-commit > /dev/null || { echo "pre-commit is missing: pipx install pre-commit==4.7.0 (see README.md)."; exit 1; }
	pre-commit install --install-hooks

dev: check-env frontend/node_modules ## Start PostgreSQL, API, worker and the Vite dev server
	$(COMPOSE) build
	$(COMPOSE) up --detach --wait postgres
	$(COMPOSE) run --rm api python manage.py migrate
	$(COMPOSE) up --detach api worker
	@echo "API: http://localhost:8000/api/v1/health/  Front: http://localhost:5173/"
	$(FRONTEND) run dev

down: ## Stop the development containers (data is kept)
	$(COMPOSE) down

logs: ## Follow the logs of the development containers
	$(COMPOSE) logs --follow

lint: lint-back lint-front ## Check the style (ruff, ESLint, Prettier, API types)

lint-back:
	$(BACKEND_RUN) sh -c "ruff check . && ruff format --check ."

lint-front: frontend/node_modules
	$(FRONTEND) run lint
	$(FRONTEND) run format:check
	$(FRONTEND) run check:api

format: format-back format-front ## Format the code (ruff, Prettier)

format-back:
	$(BACKEND_RUN) sh -c "ruff check --fix . && ruff format ."

format-front: frontend/node_modules
	$(FRONTEND) run format

test: test-back test-front ## Run the tests (pytest, Vitest)

test-back:
	$(BACKEND_RUN) pytest

test-front: frontend/node_modules
	$(FRONTEND) run test

schema: frontend/node_modules ## Export the OpenAPI schema and regenerate the front-end API types
	$(BACKEND_RUN) python manage.py spectacular --settings config.settings.test \
		--validate --fail-on-warn --file openapi.yaml
	$(FRONTEND) run generate:api

audit: frontend/node_modules ## Audit dependencies (pip-audit, npm audit)
	$(BACKEND_RUN) sh -c "uv export --quiet --frozen --no-emit-project --format requirements-txt \
		--output-file /tmp/requirements-audit.txt \
		&& pip-audit --strict --require-hashes --disable-pip -r /tmp/requirements-audit.txt"
	cd frontend && npm audit --omit=dev
	cd frontend && npm audit --audit-level=high

fix-generated: ## After a merge conflict: regenerate lockfiles, OpenAPI schema and API types
	BACKEND_RUN='$(BACKEND_RUN)' bash infra/scripts/fix-generated.sh

redo-migrations: ## Redo this branch's migrations on top of develop (after updating the branch)
	BACKEND_RUN='$(BACKEND_RUN)' bash infra/scripts/redo-migrations.sh
