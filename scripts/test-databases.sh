#!/usr/bin/env bash
# Run the tests marked `db` on MySQL (utf8mb4 and latin1) and Postgres.
# Usage: scripts/test-databases.sh <test image>
set -euo pipefail

image=$1
id=elekto-test-db-$$
password=elekto

cleanup() {
  docker rm --force --volumes "$id-mysql" "$id-postgres" >/dev/null 2>&1 || true
  docker network rm "$id" >/dev/null 2>&1 || true
}
trap cleanup EXIT

wait_for() {
  for _ in $(seq 120); do
    "$@" >/dev/null 2>&1 && return
    sleep 1
  done
  echo "Database did not start: $*" >&2
  return 1
}

mysql_query() {
  docker exec --env MYSQL_PWD="$password" "$id-mysql" mysql --host=127.0.0.1 --user=root --execute="$1"
}

run_tests() { # name, engine, host, port, user, database
  echo "=== $1"
  docker run --rm --network "$id" \
    --env TEST_DB_CONNECTION="$2" --env DB_HOST="$3" --env DB_PORT="$4" \
    --env DB_USERNAME="$5" --env DB_PASSWORD="$password" --env DB_DATABASE="$6" \
    "$image" pytest test -m db -q || failed+=("$1")
}

docker network create "$id" >/dev/null
docker run --detach --name "$id-mysql" --network "$id" --env MYSQL_ROOT_PASSWORD="$password" mysql:8.4 >/dev/null
docker run --detach --name "$id-postgres" --network "$id" \
  --env POSTGRES_PASSWORD="$password" --env POSTGRES_DB=elekto_test postgres:17-alpine >/dev/null

# Connecting over TCP skips the temporary servers both images start during setup.
wait_for mysql_query 'SELECT 1'
wait_for docker exec "$id-postgres" pg_isready --host=127.0.0.1 --username=postgres
mysql_query 'CREATE DATABASE elekto_test CHARACTER SET utf8mb4;
             CREATE DATABASE elekto_test_latin1 CHARACTER SET latin1;'

failed=()
run_tests "MySQL utf8mb4" mysql "$id-mysql" 3306 root elekto_test
run_tests "MySQL latin1" mysql "$id-mysql" 3306 root elekto_test_latin1
run_tests "Postgres" postgresql "$id-postgres" 5432 postgres elekto_test

if ((${#failed[@]})); then
  printf 'Failed on: %s\n' "${failed[@]}" >&2
  exit 1
fi
