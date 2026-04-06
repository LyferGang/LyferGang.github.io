#!/usr/bin/env bash
set -e

# Ensure consistent system user (polyclaw)
if ! id -u polyclaw >/dev/null 2>&1; then
  useradd --system --no-create-home --shell /usr/sbin/nologin polyclaw || true
fi

# Ensure install directory exists with correct ownership and permissions
install -d -m 0750 -o root -g polyclaw /opt/polyclaw
chown root:polyclaw /opt/polyclaw

# Reload systemd and attempt to enable/start the service gracefully (best-effort)
systemctl daemon-reload || true
systemctl enable --now mesh_watchdog.service || true

exit 0