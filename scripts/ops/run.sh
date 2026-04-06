#!/usr/bin/env bash
# run.sh — run preflight; only start compose if preflight succeeds
set -euo pipefail

# Do not print secrets. Fail fast on missing files.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -f "./preflight.py" ]; then
  echo "preflight.py missing" >&2
  exit 1
fi

# Run preflight in a subshell (prevents leaking env)
python3 ./preflight.py

# If preflight exited 0, proceed to start the isolated container
# Use 'docker compose' if available (v2), else fallback to 'docker-compose'
if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  DOCKER_COMPOSE_CMD="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  DOCKER_COMPOSE_CMD="docker-compose"
else
  echo "docker compose or docker-compose required" >&2
  exit 1
fi

# Start only the polyclaw service, keep it non-detached to show logs.
# We deliberately do not enable host networking or mount the docker socket.
$DOCKER_COMPOSE_CMD up --no-color --abort-on-container-exit --build polyclaw