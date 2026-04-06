#!/bin/bash
# Pineapple health check / status dashboard
# Run from laptop or remotely via Tailscale

PINE="root@100.120.41.2"
PASS="Abby760*"
SSH="sshpass -p '$PASS' ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 $PINE"

echo "╔══════════════════════════════════════╗"
echo "║      PINEAPPLE STATUS DASHBOARD      ║"
echo "╚══════════════════════════════════════╝"

eval $SSH '
echo ""
echo "=== SYSTEM ==="
uptime
free -m | head -2
df -h /overlay | tail -1

echo ""
echo "=== NETWORK ==="
echo "WAN IP: $(ip addr show eth0.2 2>/dev/null | grep "inet " | awk "{print \$2}")"
echo "LAN: $(ip addr show br-lan | grep "inet " | awk "{print \$2}")"
echo "Tailscale: $(tailscale ip -4 2>/dev/null)"

echo ""
echo "=== WIFI INTERFACES ==="
iwinfo wlan0 info 2>/dev/null | head -4
iwinfo wlan1 info 2>/dev/null | head -4

echo ""
echo "=== CONNECTED CLIENTS ==="
cat /tmp/dhcp.leases 2>/dev/null || echo "No DHCP leases"

echo ""
echo "=== TAILSCALE ==="
tailscale status 2>/dev/null

echo ""
echo "=== ACTIVE PROCESSES ==="
ps | grep -E "aircrack|hcxdump|tcpdump|reaver|bully|mdk|tailscale" | grep -v grep
echo "(none)" 
'
