#!/bin/bash
# Dick Tracy Post-Capture Analysis Pipeline
# Feed it scan data, get back intelligence

PINE="root@100.120.41.2"
PASS="Abby760*"
SSH="sshpass -p '$PASS' ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 $PINE"

ACTION="${1:-help}"

case "$ACTION" in

  # --- Pull all captures from Pineapple to laptop for analysis ---
  pull)
    echo "[*] Pulling all data from Pineapple SD card..."
    mkdir -p ~/pineapple-loot/{captures,handshakes,recon}
    sshpass -p "$PASS" scp -r -o StrictHostKeyChecking=no \
      $PINE:/sd/captures/* ~/pineapple-loot/captures/ 2>/dev/null
    sshpass -p "$PASS" scp -r -o StrictHostKeyChecking=no \
      $PINE:/sd/handshakes/* ~/pineapple-loot/handshakes/ 2>/dev/null
    sshpass -p "$PASS" scp -r -o StrictHostKeyChecking=no \
      $PINE:/sd/recon/* ~/pineapple-loot/recon/ 2>/dev/null
    echo "[+] Data pulled to ~/pineapple-loot/"
    echo "    Captures:   $(ls ~/pineapple-loot/captures/ 2>/dev/null | wc -l) files"
    echo "    Handshakes: $(ls ~/pineapple-loot/handshakes/ 2>/dev/null | wc -l) files"
    echo "    Recon:      $(ls ~/pineapple-loot/recon/ 2>/dev/null | wc -l) files"
    ;;

  # --- Convert pcapng to hashcat/john formats ---
  convert)
    FILE="$2"
    if [ -z "$FILE" ]; then
      echo "Usage: $0 convert <capture.pcapng>"
      exit 1
    fi
    BASENAME=$(basename "$FILE" .pcapng)
    echo "[*] Converting $FILE..."
    hcxpcapngtool \
      -o "${BASENAME}.22000" \
      -E "${BASENAME}_essids.txt" \
      -I "${BASENAME}_identities.txt" \
      -U "${BASENAME}_usernames.txt" \
      "$FILE" 2>&1
    HASH_COUNT=$(wc -l < "${BASENAME}.22000" 2>/dev/null || echo 0)
    ESSID_COUNT=$(wc -l < "${BASENAME}_essids.txt" 2>/dev/null || echo 0)
    echo "[+] Results:"
    echo "    Hashes (22000): $HASH_COUNT"
    echo "    ESSIDs found:   $ESSID_COUNT"
    echo "    Networks:"
    cat "${BASENAME}_essids.txt" 2>/dev/null | sort -u | head -20
    ;;

  # --- Analyze a pcap for interesting traffic ---
  pcap)
    FILE="$2"
    if [ -z "$FILE" ]; then
      echo "Usage: $0 pcap <file.pcap>"
      exit 1
    fi
    echo "[*] Analyzing $FILE..."
    echo ""
    echo "=== PACKET SUMMARY ==="
    tcpdump -r "$FILE" -q 2>/dev/null | wc -l | xargs -I{} echo "Total packets: {}"
    echo ""
    echo "=== PROTOCOLS ==="
    tcpdump -r "$FILE" -q 2>/dev/null | awk '{print $NF}' | sort | uniq -c | sort -rn | head -15
    echo ""
    echo "=== UNIQUE IPs ==="
    tcpdump -r "$FILE" -n 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+' | sort -u | head -20
    echo ""
    echo "=== DNS QUERIES ==="
    tcpdump -r "$FILE" -n port 53 2>/dev/null | grep -oE 'A\? [^ ]+' | sort | uniq -c | sort -rn | head -20
    echo ""
    echo "=== HTTP HOSTS ==="
    tcpdump -r "$FILE" -A 2>/dev/null | grep -oE 'Host: [^ ]+' | sort | uniq -c | sort -rn | head -20
    echo ""
    echo "=== CLEARTEXT CREDENTIALS (POST data) ==="
    tcpdump -r "$FILE" -A 2>/dev/null | grep -iE 'user|pass|login|email|token|auth|key' | head -10
    ;;

  # --- Scan results analyzer (from airodump CSV) ---
  csv)
    FILE="$2"
    if [ -z "$FILE" ]; then
      echo "Usage: $0 csv <airodump-output.csv>"
      exit 1
    fi
    echo "[*] Analyzing airodump CSV: $FILE"
    echo ""
    echo "=== OPEN NETWORKS (no encryption) ==="
    grep -E "OPN|^ " "$FILE" | grep "OPN" | awk -F',' '{printf "%-18s Ch:%-3s Pwr:%-4s %s\n", $1, $4, $9, $14}' | head -15
    echo ""
    echo "=== WEP NETWORKS (crackable) ==="
    grep "WEP" "$FILE" | awk -F',' '{printf "%-18s Ch:%-3s Pwr:%-4s %s\n", $1, $4, $9, $14}' | head -15
    echo ""
    echo "=== WPA/WPA2 WITHOUT WPS ==="
    grep -E "WPA|WPA2" "$FILE" | awk -F',' '{printf "%-18s Ch:%-3s Pwr:%-4s Enc:%-8s %s\n", $1, $4, $9, $6, $14}' | head -15
    echo ""
    echo "=== HIDDEN NETWORKS ==="
    grep -E "^[0-9A-F]" "$FILE" | awk -F',' '$14 ~ /^[[:space:]]*$/ {printf "%-18s Ch:%-3s Pwr:%-4s\n", $1, $4, $9}' | head -10
    echo ""
    echo "=== STRONGEST SIGNALS (closest) ==="
    grep -E "^[0-9A-F]" "$FILE" | awk -F',' '{print $9, $1, $14}' | sort -n | tail -10
    echo ""
    echo "=== CONNECTED CLIENTS ==="
    awk -F',' '/Station MAC/{found=1;next} found && /^[0-9A-F]/{printf "%-18s -> AP: %s  Pwr: %s\n", $1, $6, $4}' "$FILE" | head -20
    ;;

  # --- Nmap scan analyzer ---
  nmap-scan)
    TARGET="$2"
    if [ -z "$TARGET" ]; then
      echo "Usage: $0 nmap-scan <target_ip_or_range>"
      exit 1
    fi
    echo "[*] Running nmap scan on $TARGET via Pineapple..."
    eval $SSH "nmap -sV -sC -O --top-ports 1000 -oN /sd/recon/nmap_\$(date +%Y%m%d_%H%M%S).txt $TARGET 2>&1" | tee /tmp/nmap-results.txt
    echo ""
    echo "[+] Saved on Pineapple and local: /tmp/nmap-results.txt"
    ;;

  # --- Network map (ARP + connected devices) ---
  netmap)
    echo "[*] Mapping local network via Pineapple..."
    eval $SSH '
      echo "=== ARP TABLE ==="
      cat /proc/net/arp
      echo ""
      echo "=== DHCP LEASES ==="
      cat /tmp/dhcp.leases 2>/dev/null
      echo ""
      echo "=== INTERFACES ==="
      ip -4 addr show | grep inet
      echo ""
      echo "=== ROUTES ==="
      ip route
      echo ""
      echo "=== QUICK PING SWEEP (LAN) ==="
      for i in $(seq 1 254); do
        ping -c1 -W1 172.16.42.$i > /dev/null 2>&1 && echo "ALIVE: 172.16.42.$i" &
      done
      wait
    '
    ;;

  # --- List all captures on Pineapple ---
  list)
    echo "[*] Files on Pineapple SD card:"
    eval $SSH '
      echo "=== CAPTURES ==="
      ls -lhS /sd/captures/ 2>/dev/null || echo "(empty)"
      echo ""
      echo "=== HANDSHAKES ==="
      ls -lhS /sd/handshakes/ 2>/dev/null || echo "(empty)"
      echo ""
      echo "=== RECON ==="
      ls -lhS /sd/recon/ 2>/dev/null || echo "(empty)"
      echo ""
      echo "=== DISK ==="
      df -h /sd
    '
    ;;

  help|*)
    echo "╔══════════════════════════════════════╗"
    echo "║   DICK TRACY - ANALYSIS PIPELINE     ║"
    echo "╚══════════════════════════════════════╝"
    echo ""
    echo "Usage: pine-analyze.sh <command> [args]"
    echo ""
    echo "  pull               Pull all captures from Pineapple"
    echo "  list               List files on Pineapple SD"
    echo "  convert <pcapng>   Convert capture to hashcat format"
    echo "  pcap <file>        Analyze pcap (IPs, DNS, creds, protocols)"
    echo "  csv <file>         Analyze airodump CSV (open/WEP/WPA/hidden)"
    echo "  nmap-scan <target> Nmap scan through Pineapple"
    echo "  netmap             Map local network (ARP, DHCP, ping sweep)"
    echo ""
    ;;
esac
