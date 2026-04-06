#!/bin/bash
# Packet capture script — runs tcpdump on Pineapple, stores to SD card
# Captures can be pulled via Tailscale for analysis

PINE="root@100.120.41.2"
PASS="Abby760*"
SSH="sshpass -p '$PASS' ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 $PINE"

IFACE="${1:-br-lan}"      # Interface to capture on (br-lan, wlan0, wlan1, eth0.2)
DURATION="${2:-60}"        # Seconds
FILTER="${3:-}"            # Optional BPF filter

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
CAPTURE_FILE="/sd/captures/${TIMESTAMP}_${IFACE}.pcap"

echo "[*] Starting capture on $IFACE for ${DURATION}s..."

eval $SSH "
  mkdir -p /sd/captures
  timeout ${DURATION} tcpdump -i ${IFACE} -w ${CAPTURE_FILE} ${FILTER} 2>&1 &
  TCPID=\$!
  echo \"[+] tcpdump running (PID: \$TCPID)\"
  echo \"[*] Capture file: ${CAPTURE_FILE}\"
  sleep ${DURATION}
  kill \$TCPID 2>/dev/null
  ls -la ${CAPTURE_FILE}
  echo \"[+] Capture complete\"
"

echo "[*] Pull capture with:"
echo "  sshpass -p '$PASS' scp $PINE:${CAPTURE_FILE} ./"
