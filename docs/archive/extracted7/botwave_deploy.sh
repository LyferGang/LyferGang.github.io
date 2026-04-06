#!/usr/bin/env bash
#
# botwave_deploy.sh - Enterprise-safe deployer for Botwave GuardDog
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
PYTHON_BIN="${PYTHON_BIN:-/usr/bin/python3}"
REQUIRED_PIP_REQS="${INSTALL_DIR}/requirements.txt"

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

# Ensure service account exists
if ! id -u polyclaw >/dev/null 2>&1; then
  echo "Creating system user: polyclaw"
  useradd --system --no-create-home --shell /usr/sbin/nologin polyclaw || true
fi

# Create install dir with conservative perms
mkdir -p "$INSTALL_DIR"
chown root:polyclaw "$INSTALL_DIR"
chmod 0750 "$INSTALL_DIR"

# Copy files into place with safe permissions
cp -f "$SCRIPT_SRC" "${INSTALL_DIR}/mesh_watchdog.py"
chown root:polyclaw "${INSTALL_DIR}/mesh_watchdog.py"
chmod 0750 "${INSTALL_DIR}/mesh_watchdog.py"

cp -f "$MANIFEST_SRC" "${INSTALL_DIR}/task_manifest.json"
chown root:polyclaw "${INSTALL_DIR}/task_manifest.json"
chmod 0640 "${INSTALL_DIR}/task_manifest.json"

# If there's a requirements.txt near the script, copy it; otherwise create from built-in defaults
if [ -f "./requirements.txt" ]; then
  cp -f "./requirements.txt" "$REQUIRED_PIP_REQS"
  chown root:polyclaw "$REQUIRED_PIP_REQS"
  chmod 0640 "$REQUIRED_PIP_REQS"
else
  cat > "$REQUIRED_PIP_REQS" <<'EOF'
requests==2.31.0
scapy==2.4.5
prometheus-client==0.16.0
jsonschema==4.19.0
EOF
  chown root:polyclaw "$REQUIRED_PIP_REQS"
  chmod 0640 "$REQUIRED_PIP_REQS"
fi

# Create venv if missing
if [ ! -d "$VENV_DIR" ]; then
  echo "Creating python venv at ${VENV_DIR}..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

PYTHON_IN_VENV="${VENV_DIR}/bin/python"
PIP_IN_VENV="${VENV_DIR}/bin/pip"

# Ensure venv is usable by the service user: grant group execute/search access
chown -R root:polyclaw "$VENV_DIR"
chmod -R 0750 "$VENV_DIR"

echo "Upgrading pip and installing pinned dependencies from ${REQUIRED_PIP_REQS}..."
set +e
if ! "$PYTHON_IN_VENV" -m pip install --upgrade pip; then
  echo "WARNING: pip upgrade failed in venv; continuing." >&2
fi

if ! "$PIP_IN_VENV" install --no-cache-dir -r "$REQUIRED_PIP_REQS"; then
  echo "ERROR: pip install failed; please inspect venv and requirements." >&2
fi
set -e

# Validate manifest using the repo validator if present
if command -v "$PYTHON_BIN" >/dev/null 2>&1 && [ -f "validate_manifest.py" ]; then
  echo "Validating manifest..."
  if ! "$PYTHON_BIN" validate_manifest.py "${INSTALL_DIR}/task_manifest.json"; then
    echo "ERROR: manifest validation failed; aborting deployment." >&2
    exit 5
  fi
else
  echo "WARNING: validate_manifest.py not found or python unavailable; skipping schema validation." >&2
fi

# Deploy hardened systemd unit (if a curated unit is present in repo, copy it; otherwise instruct)
if [ -f "./mesh_watchdog.service" ]; then
  cp -f "./mesh_watchdog.service" "$SYSTEMD_PATH"
else
  cat > "${SYSTEMD_PATH}" <<'EOF'
[Unit]
Description=Botwave GuardDog Mesh Watchdog
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=polyclaw
Group=polyclaw
WorkingDirectory=/opt/polyclaw
ExecStart=/opt/polyclaw/venv/bin/python3 -u /opt/polyclaw/mesh_watchdog.py
Restart=on-failure
RestartSec=3
CapabilityBoundingSet=CAP_NET_RAW
AmbientCapabilities=CAP_NET_RAW
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ReadWritePaths=/opt/polyclaw /var/log
ReadOnlyPaths=/usr /boot /etc
RestrictAddressFamilies=AF_INET AF_INET6 AF_PACKET
StandardOutput=journal
StandardError=journal
EnvironmentFile=-/etc/mesh_watchdog.env

[Install]
WantedBy=multi-user.target
EOF
fi

chmod 0644 "${SYSTEMD_PATH}"
systemctl daemon-reload

echo "Enabling and starting ${SERVICE_NAME}..."
systemctl enable --now "${SERVICE_NAME}"

echo "Deployment finished. Service status:"
systemctl status --no-pager "${SERVICE_NAME}" || true

echo "Please verify the service process runs as 'polyclaw' and has CAP_NET_RAW."
exit 0