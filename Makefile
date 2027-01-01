.PHONY: setup up down restart logs migrate test lint format typecheck check smoke security status
setup:
	python3 scripts/setup_env.py
	uv sync --frozen
	cd frontend && npm ci
up:
	docker compose up -d --build
native-services:
	docker compose -f compose.yaml -f infrastructure/compose.native.yaml up -d db redis
down:
	docker compose down
restart:
	docker compose restart
logs:
	docker compose logs --tail=100 -f
migrate:
	docker compose run --rm migrate
test:
	uv run pytest -m 'not integration' --cov=apps --cov=packages --cov-report=term-missing --cov-report=xml
integration:
	uv run pytest -m integration
lint:
	uv run ruff check .
	uv run ruff format --check .
	cd frontend && npm run lint && npm run format:check
format:
	uv run ruff check --fix .
	uv run ruff format .
	cd frontend && npm run format
typecheck:
	uv run mypy apps config packages
	cd frontend && npm run typecheck
check: lint typecheck test
	cd frontend && npm run build
smoke:
	docker compose exec -T backend python scripts/smoke.py
security:
	mkdir -p reports
	rm -f reports/python-audit.json
	-uv run pip-audit --format json --output reports/python-audit.json
	python3 scripts/security_gate.py --report reports/python-audit.json --exceptions docs/security/exceptions.json --lockfile uv.lock --output reports/policy-python.json
	cd frontend && npm audit --audit-level=low
status:
	docker compose ps
