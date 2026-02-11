#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "DATABASE_URL is required"
  exit 1
fi

action="${1:-up}"

case "$action" in
  up)
    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/migrations/0001_init/up.sql
    ;;
  down)
    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/migrations/0001_init/down.sql
    ;;
  *)
    echo "Usage: $0 [up|down]"
    exit 1
    ;;
esac
