#!/bin/bash
# Passive WiFi recon — scan environment, report to Dick Tracy via Telegram
# Uses wlan1 in monitor mode while wlan0 stays as AP
# FOR AUTHORIZED SECURITY ASSESSMENTS ONLY

PINE="root@100.120.41.2"
PASS="Abby760*"
SSH="sshpass -p '$PASS' ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 $PINE"
SCAN_TIME="${1:-30}"  # seconds to scan (default 30)

# Dick Tracy's Telegram bot token (reads from .env)
source ~/.openclaw/.env
DT_TOKEN="$TELEGRAM_DICKTRACY_BOT_TOKEN"
DT_CHAT_ID=""  # Set your chat ID here

echo "[*] Starting passive WiFi recon (${SCAN_TIME}s)..."

# Step 1: Put wlan1 into monitor mode
eval $SSH "
  # Kill interfering processes
  airmon-ng check kill 2>/dev/null

  # Enable monitor mode on wlan1
  ip link set wlan1 down 2>/dev/null
  iw dev wlan1 set type monitor 2>/dev/null
  ip link set wlan1 up 2>/dev/null

  # Verify
  iw dev wlan1 info 2>/dev/null | grep type
"

echo "[*] Monitor mode active. Scanning for ${SCAN_TIME} seconds..."

# Step 2: Run airodump-ng scan, output to CSV
eval $SSH "
  timeout ${SCAN_TIME} airodump-ng wlan1 --write /tmp/recon --output-format csv --band abg 2>/dev/null
  echo '[+] Scan complete'
"

# Step 3: Pull results
echo "[*] Pulling scan results..."
sshpass -p "$PASS" scp -o StrictHostKeyChecking=no $PINE:/tmp/recon-01.csv /tmp/pine-recon.csv 2>/dev/null

if [ -f /tmp/pine-recon.csv ]; then
  echo "[+] Results:"
  echo ""

  # Parse APs
  echo "=== ACCESS POINTS ==="
  awk -F',' '/^[0-9A-F]/ && NF>10 {
    bssid=$1; channel=$4; speed=$5; enc=$6; cipher=$7; auth=$8; power=$9; essid=$14
    if (power != " -1") printf "%-18s Ch:%-3s Pwr:%-4s Enc:%-6s %s\n", bssid, channel, power, enc, essid
  }' /tmp/pine-recon.csv 2>/dev/null | head -30

  echo ""
  echo "=== CLIENTS ==="
  # Parse connected stations
  awk -F',' '/Station MAC/ {found=1; next} found && /^[0-9A-F]/ {
    printf "%-18s → %s (Pwr: %s)\n", $1, $6, $4
  }' /tmp/pine-recon.csv 2>/dev/null | head -20

  # Count results
  AP_COUNT=$(grep -c '^[0-9A-F]' /tmp/pine-recon.csv 2>/dev/null)
  echo ""
  echo "[+] Found $AP_COUNT targets"

  # Step 4: Send to Dick Tracy via Telegram (if token set)
  if [ -n "$DT_TOKEN" ] && [ -n "$DT_CHAT_ID" ]; then
    SUMMARY="🎯 Passive WiFi Recon Complete\n\n📡 $AP_COUNT networks found\n\n$(head -30 /tmp/pine-recon.csv)"
    curl -s "https://api.telegram.org/bot${DT_TOKEN}/sendMessage" \
      -d "chat_id=${DT_CHAT_ID}" \
      -d "text=${SUMMARY}" \
      -d "parse_mode=HTML" > /dev/null 2>&1
    echo "[+] Results sent to Dick Tracy"
  fi
else
  echo "[-] No scan results captured"
fi

# Step 5: Restore wlan1 to managed mode
eval $SSH "
  ip link set wlan1 down 2>/dev/null
  iw dev wlan1 set type managed 2>/dev/null
  ip link set wlan1 up 2>/dev/null
  echo '[+] wlan1 restored to managed mode'
"
