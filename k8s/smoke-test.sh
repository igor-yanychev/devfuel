#!/usr/bin/env bash
# Checks the running cluster: the frontend reaches the API, and data survives a pod restart.
set -euo pipefail

call_api() {
  kubectl exec deploy/frontend -- python -c "import api; $1"
}

echo "1. Add a coffee through the frontend pod"
call_api "api.create_coffee('Smoke test', 30, 80, None, '2026-01-01T10:00:00Z')"

echo "2. Delete the backend pod and wait for a new one"
kubectl delete pod -l app=backend
kubectl rollout status deployment/backend --timeout=120s

echo "3. The coffee must still be there"
call_api "assert api.list_coffees()[0]['drink_type'] == 'Smoke test'"

echo "Smoke test passed"
