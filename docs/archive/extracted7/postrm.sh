#!/usr/bin/env bash
set -e

# On package removal, try to leave the system in a clean state
if [ "$1" = "remove" ]; then
  systemctl disable --now mesh_watchdog.service || true
  systemctl daemon-reload || true

  # Remove unit file if it exists (packagers may prefer to keep unit, but we remove to avoid orphaned services)
  rm -f /etc/systemd/system/mesh_watchdog.service || true

  # Remove application files (only on full removal)
  rm -rf /opt/polyclaw || true
fi

exit 0