#!/usr/bin/env bash
# Checks the running containers: the frontend reaches the API, and data survives a restart.
set -euo pipefail

export COMPOSE_PROJECT_NAME=devfuel-test

cleanup() {
  status=$?
  if [ "$status" -ne 0 ]; then
    docker compose logs || true
  fi
  docker compose down -v
}
trap cleanup EXIT

call_api() {
  docker compose exec -T frontend python -c "import api; $1"
}

echo "1. Build and start all services"
docker compose up -d --build --wait --wait-timeout 120

echo "2. Add a coffee through the frontend container"
call_api "api.create_coffee('Smoke test', 30, 80, None, '2026-01-01T10:00:00Z')"

echo "3. Restart containers and verify data persists"
docker compose down
docker compose up -d --build --wait --wait-timeout 120
call_api "assert api.list_coffees()[0]['drink_type'] == 'Smoke test'"

echo "Smoke test passed"
