#!/usr/bin/env bash
# End-to-end assertions across the full stack: user flow, catalogue flow and
# research flow. Any failure exits non-zero and blocks deployment.
set -euo pipefail

PHP="${PHP_URL:-http://localhost:8080}"
FRONTEND="${FRONTEND_URL:-http://localhost:4200}"
EMAIL="e2e-$(date +%s)@phishlens.test"
PASS="e2e-password-123"
PASSED=0; FAILED=0

ok()   { echo "  PASS  $1"; PASSED=$((PASSED+1)); }
bad()  { echo "  FAIL  $1"; FAILED=$((FAILED+1)); }
check(){ if [ "$2" = "$3" ]; then ok "$1"; else bad "$1 (expected '$3', got '$2')"; fi; }

jqf() { python3 -c "import sys,json;d=json.load(sys.stdin);print(d$1)" 2>/dev/null || echo "__ERR__"; }

echo "== 1. service reachability =="
check "php tier responds"        "$(curl -s -o /dev/null -w '%{http_code}' "$PHP/")" "200"
check "frontend serves the SPA"  "$(curl -s -o /dev/null -w '%{http_code}' "$FRONTEND/")" "200"
check "php health is ok"         "$(curl -s "$PHP/api/health" | jqf "['status']")" "ok"
check "research service reachable through php" \
      "$(curl -s "$PHP/api/health" | jqf "['research_service']['ok']")" "True"

echo "== 2. CORS integration =="
# Use the configured frontend origin, not a hardcoded one: the API matches
# ALLOWED_ORIGIN exactly, so this assertion must follow the deployment.
CORS=$(curl -s -D- -o /dev/null -X OPTIONS "$PHP/api/scan" -H "Origin: $FRONTEND" \
       | tr -d '\r' | awk -F': ' '/[Aa]ccess-[Cc]ontrol-[Aa]llow-[Oo]rigin/{print $2}')
check "preflight allows the Angular origin" "$CORS" "$FRONTEND"

echo "== 3. user registration and session flow =="
REG=$(curl -s -X POST "$PHP/api/auth/register" -H 'Content-Type: application/json' \
      -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\"}")
TOKEN=$(echo "$REG" | jqf "['token']")
[ "$TOKEN" != "__ERR__" ] && [ -n "$TOKEN" ] && ok "registration returns a bearer token" \
  || bad "registration returned no token: $REG"

check "duplicate registration is rejected" \
  "$(curl -s -o /dev/null -w '%{http_code}' -X POST "$PHP/api/auth/register" \
     -H 'Content-Type: application/json' -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\"}")" "409"

check "login succeeds" \
  "$(curl -s -o /dev/null -w '%{http_code}' -X POST "$PHP/api/auth/login" \
     -H 'Content-Type: application/json' -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\"}")" "200"

check "login with a wrong password fails" \
  "$(curl -s -o /dev/null -w '%{http_code}' -X POST "$PHP/api/auth/login" \
     -H 'Content-Type: application/json' -d "{\"email\":\"$EMAIL\",\"password\":\"wrong\"}")" "401"

check "authenticated identity resolves" \
  "$(curl -s "$PHP/api/auth/me" -H "Authorization: Bearer $TOKEN" | jqf "['user']['email']")" "$EMAIL"

check "unauthenticated scan is refused" \
  "$(curl -s -o /dev/null -w '%{http_code}' -X POST "$PHP/api/scan" \
     -H 'Content-Type: application/json' -d '{"url":"https://www.example.com"}')" "401"

echo "== 4. research inference flow (php -> ml-service -> php) =="
SCAN1=$(curl -s -X POST "$PHP/api/scan" -H "Authorization: Bearer $TOKEN" \
        -H 'Content-Type: application/json' -d '{"url":"https://www.google.com"}')
check "bare homepage returns an in-distribution verdict" \
  "$(echo "$SCAN1" | jqf "['scan']['confidence']")" "normal"

SCAN2=$(curl -s -X POST "$PHP/api/scan" -H "Authorization: Bearer $TOKEN" \
        -H 'Content-Type: application/json' -d '{"url":"https://www.paypal.com/signin"}')
check "legitimate deep link returns a warning, not a verdict" \
  "$(echo "$SCAN2" | jqf "['scan']['result']")" "warning"
check "warning carries no confidence" \
  "$(echo "$SCAN2" | jqf "['scan']['confidence']")" "none"
check "warning is never auto-blockable" \
  "$(echo "$SCAN2" | jqf "['scan']['safe_to_block']")" "False"

check "empty url is rejected by the API" \
  "$(curl -s -o /dev/null -w '%{http_code}' -X POST "$PHP/api/scan" \
     -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"url":""}')" "422"

echo "== 5. catalogue / record management =="
check "catalogue lists both submissions" \
  "$(curl -s "$PHP/api/scans" -H "Authorization: Bearer $TOKEN" | jqf "['total']")" "2"

FIRST_ID=$(curl -s "$PHP/api/scans" -H "Authorization: Bearer $TOKEN" | jqf "['items'][0]['id']")
check "catalogue detail is retrievable" \
  "$(curl -s "$PHP/api/scans/$FIRST_ID" -H "Authorization: Bearer $TOKEN" | jqf "['scan']['id']")" "$FIRST_ID"

check "aggregate statistics are computed" \
  "$(curl -s "$PHP/api/stats" -H "Authorization: Bearer $TOKEN" | jqf "['total']")" "2"

check "another user's record is not readable" \
  "$(curl -s -o /dev/null -w '%{http_code}' "$PHP/api/scans/999999" \
     -H "Authorization: Bearer $TOKEN")" "404"

echo "== 6. session revocation =="
curl -s -o /dev/null -X POST "$PHP/api/auth/logout" -H "Authorization: Bearer $TOKEN"
check "revoked token is rejected" \
  "$(curl -s -o /dev/null -w '%{http_code}' "$PHP/api/auth/me" -H "Authorization: Bearer $TOKEN")" "401"

echo
echo "================ E2E SUMMARY ================"
echo "  passed: $PASSED    failed: $FAILED"
echo "============================================="
[ "$FAILED" -eq 0 ] || { echo "E2E gate FAILED — deployment blocked."; exit 1; }
echo "E2E gate PASSED — deployment unblocked."
