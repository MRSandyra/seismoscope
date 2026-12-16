#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
backend/.venv/bin/ruff check backend
backend/.venv/bin/mypy --config-file backend/pyproject.toml backend/src
backend/.venv/bin/python -m pytest backend/tests/unit -q -p no:cacheprovider --basetemp=".tools/pytest-$(date +%s)"
backend/.venv/bin/python -c 'from pathlib import Path; from seismoscope.api.main import app; import json; assert app.openapi()==json.loads(Path("docs/openapi.json").read_text())'
mkdir -p .tools
frontend/node_modules/.bin/openapi-typescript docs/openapi.json -o .tools/generated.ts
cmp .tools/generated.ts frontend/src/api/generated.ts
npm --prefix frontend run lint
npm --prefix frontend run build
frontend/node_modules/.bin/vitest run --root frontend
if [ "${1:-}" = --integration ]; then
  docker compose -p seismoscope-test -f compose.yaml -f compose.test.yaml up -d --wait db
  backend/.venv/bin/python scripts/test-backend.py
fi
if [ "${2:-}" = --browser ]; then
  frontend/node_modules/.bin/playwright test --config frontend/playwright.config.ts
fi
