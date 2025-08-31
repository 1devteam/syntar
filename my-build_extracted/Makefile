# -------- Config (override on CLI or via env) --------
API   ?= http://localhost:8000
TOKEN ?=

BACK  := /home/inmoa/syntar/my-build_extracted
CLI   := $(BACK)/cli/syntarctl.py
FRONT := /home/inmoa/syntar/control-panel

export SYNTAR_API=$(API)
export SYNTAR_TOKEN=$(TOKEN)

.PHONY: help
help:
	@echo "Syntar Make shortcuts (API=$(API))"
	@echo "  make run-backend          # start FastAPI (uvicorn) with autoreload"
	@echo "  make stop-backend         # kill anything on :8000"
	@echo "  make check [TOKEN=...]    # health/forks/logs[/auth]"
	@echo "  make forks                # list forks"
	@echo "  make spawn name=alpha traits='fast adaptive'"
	@echo "  make stop id=<forkId>     # STOPPED"
	@echo "  make resume id=<forkId>   # ACTIVE"
	@echo "  make delete id=<forkId>   # delete fork"
	@echo "  make missions-list id=<forkId>"
	@echo "  make missions-add id=<forkId> text='scan perimeter'"
	@echo "  make logs [limit=200] [json=1]"
	@echo "  make dev-frontend         # run Next dev server"
	@echo "  make stop-frontend        # kill anything on :3000"

.PHONY: run-backend
run-backend:
	cd $(BACK) && uvicorn syntar:app --reload

.PHONY: stop-backend
stop-backend:
	-@kill -9 $$(lsof -t -i:8000) 2>/dev/null || true

.PHONY: check
check:
	python3 -m cli.syntarctl check $(if $(TOKEN),--token '$(TOKEN)')

.PHONY: forks
forks:
	python3 -m cli.syntarctl forks

.PHONY: spawn
spawn:
	@test -n "$(name)" || (echo "usage: make spawn name=<name> traits='t1 t2'"; exit 1)
	python3 -m cli.syntarctl spawn '$(name)' --traits '$(traits)'

.PHONY: stop
stop:
	@test -n "$(id)" || (echo "usage: make stop id=<forkId>"; exit 1)
	python3 -m cli.syntarctl stop '$(id)'

.PHONY: resume
resume:
	@test -n "$(id)" || (echo "usage: make resume id=<forkId>"; exit 1)
	python3 -m cli.syntarctl resume '$(id)'

.PHONY: delete
delete:
	@test -n "$(id)" || (echo "usage: make delete id=<forkId>"; exit 1)
	python3 -m cli.syntarctl delete '$(id)'

.PHONY: missions-list
missions-list:
	@test -n "$(id)" || (echo "usage: make missions-list id=<forkId>"; exit 1)
	python3 -m cli.syntarctl missions list '$(id)'

.PHONY: missions-add
missions-add:
	@test -n "$(id)" && test -n "$(text)" || (echo "usage: make missions-add id=<forkId> text='<mission>'"; exit 1)
	python3 -m cli.syntarctl missions add '$(id)' '$(text)'

.PHONY: logs
logs:
	python3 -m cli.syntarctl logs --limit $$(test -n "$(limit)" && echo $(limit) || echo 200) $(if $(json),--json)

# ---------- Frontend ----------
.PHONY: dev-frontend
dev-frontend:
	cd $(FRONT) && npm run dev

.PHONY: stop-frontend
stop-frontend:
	-@kill -9 $$(lsof -t -i:3000) 2>/dev/null || true
