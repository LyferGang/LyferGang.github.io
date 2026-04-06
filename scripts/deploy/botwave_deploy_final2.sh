#!/usr/bin/env bash
#
# botwave_deploy.sh - Universal Deployer for Botwave GuardDog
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
REQUIRED_PIP_PKGS=(requests scapy)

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
      apt-get install -y --no-install-recommends python3 python3-venv python3-dev build-essential libpcap-dev pkg-config jq iproute2 net-tools
      apt-get install -y --no-install-recommends bpfcc-tools linux-headers-$(uname -r) || true
      ;;
    dnf|yum)
      "$PKG_MGR" install -y python3 python3-virtualenv python3-devel gcc make libpcap-devel pkgconfig jq iproute || true
      ;;
    *)
      echo "No supported package manager found; ensure python3, python3-venv and libpcap-dev are installed manually." >&2
      ;;
  esac
}

safe_copy() {
  local src="$1" dst="$2" mode="$3"
  cp -f "$src" "$dst"
  chown root:root "$dst"
  chmod "$mode" "$dst"
}

echo "Creating ${INSTALL_DIR} with root-only permissions..."
mkdir -p "$INSTALL_DIR"
chown root:root "$INSTALL_DIR"
chmod 0750 "$INSTALL_DIR"

echo "Copying files to ${INSTALL_DIR}..."
safe_copy "$SCRIPT_SRC" "${INSTALL_DIR}/mesh_watchdog.py" 0500
safe_copy "$MANIFEST_SRC" "${INSTALL_DIR}/task_manifest.json" 0600

if [ ! -d "$VENV_DIR" ]; then
  echo "Creating python venv at ${VENV_DIR}..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

PYTHON_IN_VENV="${VENV_DIR}/bin/python"

echo "Installing Python packages: ${REQUIRED_PIP_PKGS[*]} ..."
set +e
if ! command -v "$PYTHON_IN_VENV" >/dev/null 2>&1; then
  echo "WARNING: venv python not found at ${PYTHON_IN_VENV}; venv may be incomplete." >&2
fi

if ! "$PYTHON_IN_VENV" -m pip install --upgrade pip; then
  echo "WARNING: pip upgrade failed in venv; continuing to install packages and emitting errors." >&2
fi

for pkg in "${REQUIRED_PIP_PKGS[@]}"; do
  if ! "$PYTHON_IN_VENV" -m pip install "$pkg"; then
    echo "ERROR: pip install $pkg failed; please install it manually in the venv or check build deps." >&2
  fi
done
set -e

echo "Creating systemd unit ${SYSTEMD_PATH}..."
cat > "${SYSTEMD_PATH}" <<'EOF'
[Unit]
Description=Botwave GuardDog Mesh Watchdog
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
Group=root
WorkingDirectory=/opt/polyclaw
ExecStart=/opt/polyclaw/venv/bin/python3 /opt/polyclaw/mesh_watchdog.py
Restart=on-failure
RestartSec=3
StartLimitIntervalSec=60
StartLimitBurst=5
LimitNOFILE=65536

# Restrict capabilities to what's required (raw sockets)
CapabilityBoundingSet=CAP_NET_RAW
AmbientCapabilities=CAP_NET_RAW

# Minimize attack surface
NoNewPrivileges=yes
ProtectSystem=full
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/opt/polyclaw /var/log
ReadOnlyPaths=/usr /boot /etc

# Optional environment file for secrets/config (root-only)
EnvironmentFile=-/etc/mesh_watchdog.env

[Install]
WantedBy=multi-user.target
EOF

chmod 0644 "${SYSTEMD_PATH}"
systemctl daemon-reload

echo "Enabling and starting ${SERVICE_NAME}..."
systemctl enable --now "${SERVICE_NAME}"

echo "Waiting for service to initialize..."
sleep 4
echo "Service active state:"
systemctl is-active --quiet "${SERVICE_NAME}" && echo "ACTIVE" || echo "INACTIVE"

echo "Recent service logs (last 50 lines):"
journalctl -u "${SERVICE_NAME}" -n 50 --no-pager || true

echo "Running pressure tests..."
MANIFEST="${INSTALL_DIR}/task_manifest.json"
if [ -f "$MANIFEST" ]; then
  if command -v jq >/dev/null 2>&1; then
    POLY_PORTS=$(jq -r '.polyclaw_ports | join(" ")' "$MANIFEST" 2>/dev/null || true)
  else
    echo "WARNING: jq not installed; skipping port binding health checks." >&2
    POLY_PORTS=""
  fi

  for p in $POLY_PORTS; do
    if command -v ss >/dev/null 2>&1; then
      if ss -tunlp | grep -E ":${p}[[:space:]]" >/dev/null 2>&1; then
        echo "Port ${p} is bound by a process (expected if Polyclaw is active)."
      else
        echo "Port ${p} not observed bound. (This is expected if Polyclaw not yet running.)"
      fi
    elif command -v netstat >/dev/null 2>&1; then
      if netstat -tunlp | grep -E ":${p}[[:space:]]" >/dev/null 2>&1; then
        echo "Port ${p} is bound by a process (expected if Polyclaw is active)."
      else
        echo "Port ${p} not observed bound. (This is expected if Polyclaw not yet running.)"
      fi
    else
      echo "WARNING: neither ss nor netstat found; cannot check port ${p} binding." >&2
    fi
  done
fi

echo "Deployment complete. Review logs at /var/log/mesh_watchdog.log and systemd status."
exit 0