#!/usr/bin/env bash
#
# botwave_deploy.sh - Hardened deployer for Botwave GuardDog
# Usage: sudo ./botwave_deploy.sh /path/to/mesh_watchdog.py /path/to/task_manifest.json
#
set -euo pipefail
IFS=$'\n\t'

SCRIPT_SRC="${1:-}"
MANIFEST_SRC="${2:-}"
INSTALL_DIR="/opt/polyclaw"
SERVICE_NAME="mesh_watchdog.service"
SYSTEMD_PATH="/etc/systemd/system/${SERVICE_NAME}"
VENV_DIR="${INSTALL_DIR}/venv"
PYTHON_BIN="/usr/bin/python3"
PIP_BIN="${VENV_DIR}/bin/pip"
REQUIRED_PIP_PKGS=(requests scapy)
PIP_LOG="/var/log/polyclaw_pip_install.log"
ENV_FILE="/etc/default/mesh_watchdog"
SCHEMA="manifest.schema.json"

# Root check
if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: must run as root" >&2
  exit 1
fi

usage() {
  echo "Usage: $0 /path/to/mesh_watchdog.py /path/to/task_manifest.json"
  exit 2
}

if [ -z "$SCRIPT_SRC" ] || [ -z "$MANIFEST_SRC" ]; then
  usage
fi

if [ ! -f "$SCRIPT_SRC" ]; then
  echo "ERROR: mesh_watchdog script not found: $SCRIPT_SRC" >&2
  exit 3
fi

if [ ! -f "$MANIFEST_SRC" ]; then
  echo "ERROR: manifest not found: $MANIFEST_SRC" >&2
  exit 4
fi

detect_pkg_manager() {
  if command -v apt-get >/dev/null 2>&1; then
    echo "apt"
  elif command -v dnf >/dev/null 2>&1; then
    echo "dnf"
  elif command -v yum >/dev/null 2>&1; then
    echo "yum"
  else
    echo "none"
  fi
}

PKG_MGR="$(detect_pkg_manager)"
echo "Detected package manager: ${PKG_MGR}"

install_system_deps() {
  echo "Installing system dependencies (best-effort)..."
  case "$PKG_MGR" in
    apt)
      apt-get update -y
      apt-get install -y --no-install-recommends \
        python3 python3-venv python3-dev build-essential libpcap-dev pkg-config jq iproute2 zip
      apt-get install -y --no-install-recommends bpfcc-tools linux-headers-$(uname -r) || true
      ;;
    dnf|yum)
      "$PKG_MGR" install -y python3 python3-virtualenv python3-devel gcc make libpcap-devel pkgconfig jq iproute2 zip || true
      ;;
    *)
      echo "No supported package manager found; ensure python3, python3-venv, jq and libpcap-dev are installed manually." >&2
      ;;
  esac
}

safe_install() {
  local src="$1" dst="$2" mode="$3"
  install -o root -g root -m "$mode" "$src" "$dst"
}

require_tools() {
  for t in systemctl jq; do
    if ! command -v "$t" >/dev/null 2>&1; then
      echo "ERROR: required tool '$t' is not installed" >&2
      exit 5
    fi
  done
  if ! command -v ss >/dev/null 2>&1 && ! command -v ip >/dev/null 2>&1; then
    echo "ERROR: neither 'ss' nor 'ip' found; install iproute2" >&2
    exit 6
  fi
}

echo "Creating ${INSTALL_DIR} with root-only permissions..."
mkdir -p "$INSTALL_DIR"
chown root:root "$INSTALL_DIR"
chmod 0750 "$INSTALL_DIR"

install_system_deps
require_tools

echo "Copying files to ${INSTALL_DIR}..."
safe_install "$SCRIPT_SRC" "${INSTALL_DIR}/mesh_watchdog.py" 0500
safe_install "$MANIFEST_SRC" "${INSTALL_DIR}/task_manifest.json" 0600

# optional requirements.txt support
if [ -f "./requirements.txt" ]; then
  cp -f "./requirements.txt" "${INSTALL_DIR}/requirements.txt"
  chown root:root "${INSTALL_DIR}/requirements.txt"
  chmod 0644 "${INSTALL_DIR}/requirements.txt"
fi

if [ ! -d "$VENV_DIR" ]; then
  echo "Creating python venv at ${VENV_DIR}..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

mkdir -p /var/log
chown root:root /var/log
chmod 0750 /var/log
: > "$PIP_LOG"
chown root:root "$PIP_LOG"
chmod 0640 "$PIP_LOG"

echo "Installing Python packages: ${REQUIRED_PIP_PKGS[*]} (logs -> $PIP_LOG) ..."
set +e
"$PIP_BIN" install --upgrade pip >>"$PIP_LOG" 2>&1 || echo "WARNING: pip upgrade failed; check $PIP_LOG" >&2

if [ -f "${INSTALL_DIR}/requirements.txt" ]; then
  "$PIP_BIN" install -r "${INSTALL_DIR}/requirements.txt" >>"$PIP_LOG" 2>&1 || {
    echo "ERROR: pip install -r requirements.txt failed; check $PIP_LOG" >&2
  }
else
  for pkg in "${REQUIRED_PIP_PKGS[@]}"; do
    "$PIP_BIN" install "$pkg" >>"$PIP_LOG" 2>&1 || {
      echo "WARNING: pip install $pkg failed; check $PIP_LOG" >&2
    }
  done
fi
set -e

# Basic manifest sanity check using local schema (if present)
if [ -f "$SCHEMA" ]; then
  python3 manifest_validate.py "${INSTALL_DIR}/task_manifest.json" || {
    echo "ERROR: manifest failed schema validation" >&2
    exit 8
  }
else
  # fallback jq check
  jq empty "${INSTALL_DIR}/task_manifest.json" >/dev/null 2>&1 || {
    echo "ERROR: manifest JSON invalid: ${INSTALL_DIR}/task_manifest.json" >&2
    exit 7
  }
fi

# Create systemd unit (using unprivileged-service by default if polyclaw user exists)
if id -u polyclaw >/dev/null 2>&1; then
  echo "Using unprivileged systemd unit (polyclaw user detected)..."
  UNIT_SRC="mesh_watchdog.service.unprivileged"
else
  echo "No 'polyclaw' user detected; falling back to root service. Recommend creating system user 'polyclaw' for least privilege."
  UNIT_SRC="mesh_watchdog.service.root"
fi

echo "Installing systemd unit..."
install -m 0644 "$UNIT_SRC" "$SYSTEMD_PATH"
systemctl daemon-reload

echo "Enabling and starting ${SERVICE_NAME}..."
systemctl enable --now "${SERVICE_NAME}"

echo "Waiting for service to initialize..."
sleep 4
echo "Service active state:"
systemctl is-active --quiet "${SERVICE_NAME}" && echo "ACTIVE" || echo "INACTIVE"

echo "Recent service logs (last 50 lines):"
journalctl -u "${SERVICE_NAME}" -n 50 --no-pager || true

# Quick health probe: check configured ports
echo "Running pressure tests..."
MANIFEST="${INSTALL_DIR}/task_manifest.json"
if [ -f "$MANIFEST" ]; then
  POLY_PORTS=$(jq -r '.polyclaw_ports | join(" ")' "$MANIFEST" 2>/dev/null || true)
  for p in $POLY_PORTS; do
    if ss -tunlp | grep -E ":${p}[[:space:]]" >/dev/null 2>&1; then
      echo "Port ${p} is bound by a process (expected if Polyclaw is active)."
    else
      echo "Port ${p} not observed bound. (This is expected if Polyclaw not yet running.)"
    fi
  done
fi

echo "Deployment complete. Review logs with: journalctl -u ${SERVICE_NAME} and $PIP_LOG"
exit 0