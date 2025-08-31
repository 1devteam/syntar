# ---------------------------
# Syntar Makefile
# ---------------------------

PYTHON=python3
BACKEND_DIR=./my-build_extracted
FRONTEND_DIR=./control-panel
VENV=$(BACKEND_DIR)/.venv

# ---------------------------
# Venv
# ---------------------------
venv:
	$(PYTHON) -m venv $(VENV)
	@echo "Run 'source $(VENV)/bin/activate' to activate"

activate:
	@echo "source $(VENV)/bin/activate"

# ---------------------------
# Backend
# ---------------------------
run-backend:
	cd $(BACKEND_DIR) && source .venv/bin/activate && uvicorn syntar:app --reload --host 0.0.0.0 --port 8000

stop-backend:
	@pkill -f "uvicorn syntar:app" || true

restart-backend: stop-backend run-backend

# ---------------------------
# Frontend
# ---------------------------
run-frontend:
	cd $(FRONTEND_DIR) && npm run dev -- --webpack

stop-frontend:
	@pkill -f "next dev" || true

restart-frontend: stop-frontend run-frontend

# ---------------------------
# CLI
# ---------------------------
check:
	cd $(BACKEND_DIR) && source .venv/bin/activate && $(PYTHON) -m cli.syntarctl check

spawn:
	cd $(BACKEND_DIR) && source .venv/bin/activate && $(PYTHON) -m cli.syntarctl spawn $(name) --traits "$(traits)"

logs:
	cd $(BACKEND_DIR) && source .venv/bin/activate && $(PYTHON) -m cli.syntarctl logs --limit 50

# ---------------------------
# Tests
# ---------------------------
test:
	cd $(BACKEND_DIR) && source .venv/bin/activate && pytest -v

test-frontend:
	cd $(FRONTEND_DIR) && npm run test

test-all: test test-frontend
