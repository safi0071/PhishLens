#!/usr/bin/env bash
# Block until every service answers, or fail the pipeline with diagnostics.
set -euo pipefail

PHP_URL="${PHP_URL:-http://localhost:8080}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:4200}"
DEADLINE=$((SECONDS + 180))

wait_for() {
  local name="$1" url="$2"
  echo -n "waiting for ${name} at ${url} "
  until curl -fsS --max-time 3 "${url}" >/dev/null 2>&1; do
    if (( SECONDS > DEADLINE )); then
      echo " TIMEOUT"
      docker compose ps || true
      docker compose logs --no-color --tail=100 || true
      exit 1
    fi
    echo -n "."
    sleep 2
  done
  echo " ok"
}

wait_for "php tier"  "${PHP_URL}/"
wait_for "frontend"  "${FRONTEND_URL}/"

# The PHP health endpoint reports 503 until the research service answers, so
# this also proves cross-container communication over the bridge network.
echo -n "waiting for php -> ml-service orchestration "
until [ "$(curl -s -o /dev/null -w '%{http_code}' "${PHP_URL}/api/health")" = "200" ]; do
  if (( SECONDS > DEADLINE )); then
    echo " TIMEOUT"
    curl -s "${PHP_URL}/api/health" || true
    docker compose logs --no-color --tail=100 || true
    exit 1
  fi
  echo -n "."
  sleep 2
done
echo " ok"
echo "stack is up"
