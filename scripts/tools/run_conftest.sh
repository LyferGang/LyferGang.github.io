#!/usr/bin/env bash
# Lightweight helper to run conftest policies against compose and config
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
POLICY_DIR="$ROOT/policy"

if ! command -v conftest >/dev/null 2>&1; then
  echo "conftest not installed. Install: https://www.conftest.dev/#install" >&2
  exit 2
fi

echo "[*] Testing docker-compose.yml with policy..."
conftest test "$ROOT/docker-compose.yml" --policy "$POLICY_DIR" || exit 1

echo "[*] Testing polyclaw.config.json with policy..."
conftest test "$ROOT/polyclaw.config.json" --policy "$POLICY_DIR" || exit 1

echo "[OK] Conftest checks passed."