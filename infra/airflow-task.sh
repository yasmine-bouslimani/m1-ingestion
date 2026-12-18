#!/usr/bin/env bash
set -euo pipefail

cd "$NOVA_S9_ROOT"
source infra/env.sh
source infra/s78.env
export PGPASSWORD="$(<.runtime/pg-password)"
exec "$PY" -m orchestration.novamarket "$1"
