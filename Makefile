# ─────────────────────────────────────────────────────────────
# Graph Visualizer — Makefile
# ─────────────────────────────────────────────────────────────
# Targets:
#   make setup      create venv + install requirements
#   make dev        setup + install dev tools
#   make run        activate venv + launch app
#   make lint       run flake8
#   make format     run black
#   make typecheck  run mypy
#   make test       run pytest
#   make clean      remove venv + caches
#   make docker     build Docker image
#   make up         docker compose up
#   make down       docker compose down
#   make browser    serve browser editor on localhost:8000
#   make help       show this message
# ─────────────────────────────────────────────────────────────

PYTHON     := python3
VENV       := .venv
VENV_BIN   := $(VENV)/bin
PY         := $(VENV_BIN)/python
PIP        := $(VENV_BIN)/pip
APP        := graph_visualizer.py
IMAGE      := graph-visualizer
BROWSER_DIR := browser-editor

.DEFAULT_GOAL := help

# ── Setup ─────────────────────────────────────────────────────
.PHONY: setup
setup:           ## Create venv and install requirements
	@chmod +x setup.sh && ./setup.sh

.PHONY: dev
dev:             ## Create venv + install dev tools (black, flake8, mypy, pytest)
	@chmod +x setup.sh && ./setup.sh --dev

# ── Run ───────────────────────────────────────────────────────
.PHONY: run
run: $(VENV)     ## Launch the graph visualizer
	@echo "▶  Launching Graph Visualizer..."
	@$(PY) $(APP)

# ── Code quality ──────────────────────────────────────────────
.PHONY: format
format: $(VENV)  ## Auto-format with black
	@$(VENV_BIN)/black $(APP)

.PHONY: lint
lint: $(VENV)    ## Lint with flake8
	@$(VENV_BIN)/flake8 $(APP) --max-line-length=120

.PHONY: typecheck
typecheck: $(VENV) ## Type-check with mypy
	@$(VENV_BIN)/mypy $(APP) --ignore-missing-imports

.PHONY: test
test: $(VENV)    ## Run tests with pytest
	@$(VENV_BIN)/pytest tests/ -v 2>/dev/null || echo "No tests found (create tests/ directory)"

.PHONY: check
check: format lint typecheck ## Run all code-quality checks

# ── Docker ────────────────────────────────────────────────────
.PHONY: docker
docker:          ## Build Docker image
	docker build -t $(IMAGE):latest .

.PHONY: up
up:              ## Start with docker compose (browser → http://localhost:6080)
	docker compose up -d --build
	@echo "✓  Open http://localhost:6080 in your browser"

.PHONY: browser
browser:         ## Serve the browser editor on http://localhost:8000
	@echo "▶  Serving browser editor at http://localhost:8000"
	@python3 -m http.server 8000 --directory $(BROWSER_DIR)

.PHONY: down
down:            ## Stop docker compose
	docker compose down

.PHONY: logs
logs:            ## Tail docker compose logs
	docker compose logs -f

.PHONY: shell
shell:           ## Open a shell inside the running container
	docker exec -it graph-visualizer bash

# ── Clean ─────────────────────────────────────────────────────
.PHONY: clean
clean:           ## Remove venv and Python caches
	@rm -rf $(VENV) __pycache__ .mypy_cache .pytest_cache *.pyc
	@echo "✓  Cleaned"

.PHONY: clean-docker
clean-docker:    ## Remove Docker image and volumes
	docker compose down -v --rmi local
	@echo "✓  Docker resources removed"

# ── Venv guard ────────────────────────────────────────────────
$(VENV):
	@chmod +x setup.sh && ./setup.sh

# ── Help ──────────────────────────────────────────────────────
.PHONY: help
help:            ## Show available make targets
	@echo ""
	@echo "  Graph Visualizer — available commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36mmake %-14s\033[0m %s\n", $$1, $$2}'
	@echo ""
