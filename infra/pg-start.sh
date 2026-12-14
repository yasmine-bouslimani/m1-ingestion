#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source infra/env.sh
"$PG_BIN/pg_ctl" -D "$PWD/.runtime/pg-data" \
  -l "$PWD/.runtime/postgresql.log" \
  -o "-h 127.0.0.1 -p $PGPORT -k '$PWD/.runtime/pg-socket'" \
  -w start
