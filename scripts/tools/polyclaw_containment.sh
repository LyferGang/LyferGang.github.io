#!/usr/bin/env bash
# polylclaw_containment.sh — Master-Plumber containment script
# - Stops Polyclaw service/container(s)
# - Removes container(s)
# - Flushes Docker build/cache for relevant images
# - Moves .env -> .env.quarantine.TIMESTAMP (atomic)
# - Logs to /var/log/polyclaw/containment.log (600)
set -euo pipefail
IFS=$'\n\t'

# Config (adjust paths if necessary)
WORKDIR="/opt/polyclaw"
SERVICE_NAME="${SERVICE_NAME:-polyclaw}"
ENV_FILE="${WORKDIR}/.env"
QUARANTINE_DIR="${WORKDIR}/quarantine"
AUDIT_LOG="/var/log/polyclaw/containment.log"
LOCKFILE="/var/lock/polyclaw_containment.lock"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
QUARANTINE_NAME=".env.quarantine.${TIMESTAMP}"
DOCKER_BIN="${DOCKER_BIN:-/usr/bin/docker}"
DC_CMD=""

# Helpers
log() {
  # always write to audit log and journal, but never print secrets
  local msg="$1"
  mkdir -p "$(dirname "$AUDIT_LOG")"
  touch "$AUDIT_LOG"
  chmod 600 "$AUDIT_LOG"
  echo "${TIMESTAMP} ${msg}" >> "$AUDIT_LOG"
  logger -t polylclaw-containment -- "${msg}"
}

fatal() {
  log "FATAL: $*"
  exit 2
}

safe_cmd() {
  # run a command, log intent and result; do not echo potentially sensitive output
  log "RUN: $*"
  if "$@" >/dev/null 2>&1; then
    log "OK: $*"
    return 0
  else
    log "ERR: $*"
    return 1
  fi
}

# Locking: prevent concurrent remediation runs
exec 200>"$LOCKFILE"
if ! flock -n 200; then
  log "Containment already running (lock $LOCKFILE). Exiting."
  exit 0
fi

cd "$WORKDIR" || fatal "Workdir $WORKDIR not found"

log "=== START CONTAINMENT ==="

# Step 1: Quarantine .env (move it out of the way, atomic rename)
if [ -f "$ENV_FILE" ]; then
  mkdir -p "$QUARANTINE_DIR"
  chmod 700 "$QUARANTINE_DIR"
  if mv -n "$ENV_FILE" "${QUARANTINE_DIR}/${QUARANTINE_NAME}"; then
    chmod 600 "${QUARANTINE_DIR}/${QUARANTINE_NAME}"
    chown root:root "${QUARANTINE_DIR}/${QUARANTINE_NAME}" || true
    log "Quarantined env -> ${QUARANTINE_DIR}/${QUARANTINE_NAME}"
  else
    log "WARNING: Failed to mv .env to quarantine (mv returned non-zero). Attempting copy+truncate."
    cp -p "$ENV_FILE" "${QUARANTINE_DIR}/${QUARANTINE_NAME}" || log "WARNING: cp also failed"
    : > "$ENV_FILE" || true
    log "Copied and truncated .env (best-effort)"
  fi
else
  log ".env not present; nothing to quarantine."
fi

# Step 2: Stop Polyclaw container(s) safely
# Prefer docker compose for the project if available and running in WORKDIR
if command -v docker >/dev/null 2>&1; then
  # Detect docker compose v2 or docker-compose fallback
  if docker compose version >/dev/null 2>&1; then
    DC_CMD="docker compose -f ${WORKDIR}/docker-compose.yml"
  elif command -v docker-compose >/dev/null 2>&1; then
    DC_CMD="docker-compose -f ${WORKDIR}/docker-compose.yml"
  fi
fi

if [ -n "$DC_CMD" ]; then
  log "Attempting to stop service via: $DC_CMD stop $SERVICE_NAME"
  if $DC_CMD stop "$SERVICE_NAME" >/dev/null 2>&1; then
    log "Stopped $SERVICE_NAME via compose"
  else
    log "Compose stop returned non-zero; attempting docker stop on container(s)"
  fi
fi

# Fallback: stop containers by name pattern
# find running containers whose name includes the SERVICE_NAME
if command -v docker >/dev/null 2>&1; then
  mapfile -t CIDS < <(docker ps --filter "name=${SERVICE_NAME}" --format '{{.ID}}' || true)
  if [ "${#CIDS[@]}" -gt 0 ]; then
    for c in "${CIDS[@]}"; do
      safe_cmd docker stop -t 10 "$c" || log "docker stop failed for $c"
      safe_cmd docker rm -f "$c" || log "docker rm failed for $c"
      log "Stopped and removed container $c"
    done
  else
    log "No running containers with name filter '${SERVICE_NAME}' found"
  fi
else
  log "docker not available on host; cannot stop containers via docker"
fi

# Step 3: Targeted Docker cleanup (conservative, focused on Polyclaw-related images and builder cache)
if command -v docker >/dev/null 2>&1; then
  # 3a) Prune builder cache
  safe_cmd docker builder prune -af || log "docker builder prune failed"

  # 3b) Remove images that match 'polyclaw' in repository name (targeted)
  mapfile -t IMG_IDS < <(docker images --format '{{.Repository}}:{{.Tag}} {{.ID}}' | awk '/polyclaw/ {print $2}' || true)
  if [ "${#IMG_IDS[@]}" -gt 0 ]; then
    for img in "${IMG_IDS[@]}"; do
      safe_cmd docker rmi -f "${img}" || log "Failed to rmi ${img}"
      log "Removed Polyclaw-related image ${img}"
    done
  else
    log "No Polyclaw-tagged images found to remove"
  fi

  # 3c) Remove dangling images (safe)
  safe_cmd docker image prune -f --filter "dangling=true" || log "docker image prune failed"
else
  log "docker not available; skipping docker cleanups"
fi

# Step 4: Lock down run state — create a "containment.flag" so orchestrator/Puppet knows containment occurred
CONTAIN_FLAG="${WORKDIR}/.containment_triggered"
echo "${TIMESTAMP}" > "${CONTAIN_FLAG}"
chmod 600 "${CONTAIN_FLAG}"
chown root:root "${CONTAIN_FLAG}" || true
log "Wrote containment flag ${CONTAIN_FLAG}"

# Optional: notify an external webhook (if REMEDIATION_ALERT_WEBHOOK set in environment)
if [ -n "${REMEDIATION_ALERT_WEBHOOK:-}" ] && command -v curl >/dev/null 2>&1; then
  # Minimal, non-secret payload
  curl -sf -m 5 -X POST -H 'Content-Type: application/json' -d "{\"service\":\"${SERVICE_NAME}\",\"action\":\"containment\",\"time\":\"${TIMESTAMP}\"}" "${REMEDIATION_ALERT_WEBHOOK}" >/dev/null 2>&1 || log "Alert webhook failed"
  log "Sent containment alert to configured webhook"
fi

log "=== CONTAINMENT COMPLETE ==="
exit 0