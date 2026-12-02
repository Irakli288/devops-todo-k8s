#!/usr/bin/env bash
# Проверка CRUD через Service Kubernetes. BASE_URL – адрес сервиса todo-api.
set -euo pipefail
BASE_URL="${BASE_URL:-http://localhost:8080}"

req() { curl -sS -w '\n%{http_code}' "$@"; }
check() { # check <ожидаемый код> <ответ>
  local code; code=$(tail -n1 <<<"$2")
  if [[ "$code" != "$1" ]]; then echo "FAIL: expected $1, got $code"; echo "$2"; exit 1; fi
  head -n -1 <<<"$2"
}

echo "== health";  check 200 "$(req "$BASE_URL/health")"
echo "== create";  body=$(check 201 "$(req -X POST -H 'Content-Type: application/json' -d '{"title":"smoke test"}' "$BASE_URL/todos")")
echo "$body"
id=$(sed -E 's/.*"id": ?"([0-9a-f]{24})".*/\1/' <<<"$body")
echo "== read";    check 200 "$(req "$BASE_URL/todos/$id")"
echo "== update";  check 200 "$(req -X PUT -H 'Content-Type: application/json' -d '{"done":true}' "$BASE_URL/todos/$id")" | grep -q '"done": *true'
echo "done=true"
echo "== list";    check 200 "$(req "$BASE_URL/todos")" | grep -q "$id"
echo "found $id"
echo "== delete";  check 204 "$(req -X DELETE "$BASE_URL/todos/$id")"
echo "== gone";    check 404 "$(req "$BASE_URL/todos/$id")"
echo "SMOKE TEST PASSED"
