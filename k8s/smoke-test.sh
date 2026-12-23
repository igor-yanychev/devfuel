#!/usr/bin/env bash
# Checks the running cluster: the frontend reaches the API, and data survives a pod restart.
set -euo pipefail

call_api() {
  kubectl exec deploy/frontend -- python -c "import api; $1"
}

# A ready pod can need a few more seconds until other pods reach it by its service name
wait_for_api() {
  for _ in $(seq 30); do
    if call_api "api.list_coffees()" 2>/dev/null; then
      return
    fi
    sleep 2
  done
  echo "The frontend cannot reach the API"
  exit 1
}

wait_for_api
echo "1. Add a coffee through the frontend pod"
call_api "api.create_coffee('Smoke test', 30, 80, None, '2026-01-01T10:00:00Z')"

echo "2. Delete the backend pod and wait for a new one"
old_pod=$(kubectl get pod -l app=backend -o name)
kubectl delete "$old_pod"
kubectl wait --for=condition=Ready pod -l app=backend --timeout=120s
new_pod=$(kubectl get pod -l app=backend -o name)
if [ "$old_pod" = "$new_pod" ]; then
  echo "The pod was not replaced"
  exit 1
fi
wait_for_api

echo "3. The coffee must still be there"
call_api "assert api.list_coffees()[0]['drink_type'] == 'Smoke test'"

echo "Smoke test passed"
