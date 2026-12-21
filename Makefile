# Raccourcis (Linux/macOS/CI). Sous Windows, lancer directement les scripts avec Git Bash.
IMAGE ?= devops-api:dev
.PHONY: install lint test sast build compose-up compose-down kind-up deploy port-forward load kind-down

install:      ; python -m pip install -r requirements-dev.txt
lint:         ; ruff check . && ruff format --check . && bash scripts/count-lines.sh
test:         ; pytest --cov --cov-report=term-missing
sast:         ; bandit -r app -c pyproject.toml
build:        ; docker build -t $(IMAGE) .
compose-up:   ; docker compose up -d --build
compose-down: ; docker compose down
kind-up:      ; bash scripts/kind-up.sh
deploy:       ; bash scripts/deploy.sh $(IMAGE)
port-forward: ; bash scripts/port-forward.sh
load:         ; bash scripts/load.sh http://localhost:8081 100
kind-down:    ; bash scripts/kind-down.sh
