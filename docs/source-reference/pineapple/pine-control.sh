#!/bin/bash
# Master control script — Dick Tracy's remote Pineapple command center
# All commands executed over Tailscale mesh

PINE="root@100.120.41.2"
PASS="Abby760*"
SSH="sshpass -p '$PASS' ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 $PINE"
SCRIPT_DIR="$(dirname "$0")"

case "${1:-help}" in
  status)
    $SCRIPT_DIR/pine-status.sh
    ;;
  recon)
    $SCRIPT_DIR/pine-recon.sh "${2:-30}"
    ;;
  capture)
    $SCRIPT_DIR/pine-capture.sh "${2:-br-lan}" "${3:-60}" "${4:-}"
    ;;
  opsec)
    $SCRIPT_DIR/pine-opsec.sh "${2:-status}"
    ;;
  monitor-on)
    echo "[*] Enabling monitor mode on wlan1..."
    eval $SSH '
      ip link set wlan1 down
      iw dev wlan1 set type monitor
      ip link set wlan1 up
      iw dev wlan1 info | grep type
      echo "[+] Monitor mode enabled"
    '
    ;;
  monitor-off)
    echo "[*] Disabling monitor mode..."
    eval $SSH '
      ip link set wlan1 down
      iw dev wlan1 set type managed
      ip link set wlan1 up
      echo "[+] Managed mode restored"
    '
    ;;
  scan-live)
    echo "[*] Live scan (Ctrl+C to stop)..."
    eval $SSH '
      ip link set wlan1 down 2>/dev/null
      iw dev wlan1 set type monitor 2>/dev/null
      ip link set wlan1 up 2>/dev/null
      airodump-ng wlan1 --band abg
    '
    ;;
  clients)
    echo "[*] Connected clients..."
    eval $SSH 'cat /tmp/dhcp.leases; echo "---"; arp -a'
    ;;
  shell)
    echo "[*] Dropping to Pineapple shell..."
    sshpass -p "$PASS" ssh -o StrictHostKeyChecking=no $PINE
    ;;
  reboot)
    echo "[*] Rebooting Pineapple..."
    eval $SSH 'reboot'
    ;;
  exec)
    shift
    echo "[*] Running: $@"
    eval $SSH "$@"
    ;;
  help|*)
    echo "╔══════════════════════════════════════╗"
    echo "║   DICK TRACY - PINEAPPLE CONTROL     ║"
    echo "╚══════════════════════════════════════╝"
    echo ""
    echo "Usage: pine-control.sh <command> [args]"
    echo ""
    echo "  status         - System dashboard"
    echo "  recon [secs]   - Passive WiFi scan (default 30s)"
    echo "  capture <iface> <secs> [filter] - Packet capture"
    echo "  opsec <action> - OPSEC (status|mac-rotate|dns-encrypt|lockdown|exit-node)"
    echo "  monitor-on     - Enable monitor mode on wlan1"
    echo "  monitor-off    - Disable monitor mode"
    echo "  scan-live      - Live airodump-ng (interactive)"
    echo "  clients        - Show connected clients"
    echo "  shell          - SSH into Pineapple"
    echo "  reboot         - Reboot Pineapple"
    echo "  exec <cmd>     - Run arbitrary command"
    echo ""
    ;;
esac
