#!/bin/bash
# ============================================================
# DICK TRACY PENTEST TOOLKIT
# Type a keyword to trigger automated pentest scripts
# No API calls needed — pure local bash execution
#
# Usage: dt <keyword> [args]
# ============================================================

EXT="/mnt/external/laptop-offload"
WORDLISTS="$EXT/wordlists"
SECLISTS="$EXT/seclists"
RULES="$WORDLISTS/hashcat-rules"
HCXCONF="$WORDLISTS/hcxdumptool-configs"
OUTDIR="$HOME/.openclaw/workspace/dicktracy/loot"
mkdir -p "$OUTDIR"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

banner() {
    echo -e "${RED}"
    echo "  ╔══════════════════════════════════════╗"
    echo "  ║       🔍 DICK TRACY TOOLKIT 🔍       ║"
    echo "  ╚══════════════════════════════════════╝"
    echo -e "${NC}"
}

help_menu() {
    banner
    echo -e "${CYAN}RECON:${NC}"
    echo "  scan       [target]     — Full Nmap scan (TCP SYN + service detection)"
    echo "  quickscan  [target]     — Fast top-1000 port scan"
    echo "  udpscan    [target]     — UDP top-100 scan"
    echo "  vulnscan   [target]     — Nmap vulnerability scripts"
    echo "  discover   [subnet]     — Network host discovery (ARP + ping)"
    echo "  dns        [domain]     — DNS enumeration (subdomains, records)"
    echo "  osint      [domain]     — Passive OSINT (whois, DNS, headers)"
    echo ""
    echo -e "${CYAN}WIFI:${NC}"
    echo "  wifiscan                — Scan nearby WiFi networks"
    echo "  capture    [interface]  — Start hcxdumptool PMKID capture"
    echo "  targeted   [bssid] [if] — Targeted AP capture"
    echo "  convert    [pcapng]     — Convert capture to hashcat format"
    echo "  crack      [hashfile]   — Crack with rockyou + rules"
    echo "  crackfast  [hashfile]   — Quick crack (fast rules only)"
    echo ""
    echo -e "${CYAN}WEB:${NC}"
    echo "  dirbust    [url]        — Directory brute-force (ffuf)"
    echo "  subdomains [domain]     — Subdomain enumeration"
    echo "  headers    [url]        — Security header analysis"
    echo "  ssl        [host]       — SSL/TLS analysis"
    echo "  spider     [url]        — Web spider/crawler"
    echo ""
    echo -e "${CYAN}PASSWORDS:${NC}"
    echo "  spray      [target] [user] — Password spray attack"
    echo "  brute      [service] [target] [user] — Service brute-force"
    echo "  hashid     [hash]       — Identify hash type"
    echo ""
    echo -e "${CYAN}UTILS:${NC}"
    echo "  monitor    [interface]  — Put WiFi adapter in monitor mode"
    echo "  managed    [interface]  — Return WiFi to managed mode"
    echo "  macchange  [interface]  — Randomize MAC address"
    echo "  loot                    — List all captured loot"
    echo "  clean                   — Clean temp files"
    echo ""
}

timestamp() { date +"%Y%m%d_%H%M%S"; }

# ============================================================
# RECON COMMANDS
# ============================================================

cmd_scan() {
    local target="${1:?Usage: dt scan <target>}"
    local out="$OUTDIR/nmap_full_${target}_$(timestamp).xml"
    echo -e "${GREEN}[+] Full TCP SYN scan on $target${NC}"
    sudo nmap -sS -sV -sC -O -A -p- --open -oX "$out" -oN "${out%.xml}.txt" "$target"
    echo -e "${GREEN}[+] Results saved to $out${NC}"
}

cmd_quickscan() {
    local target="${1:?Usage: dt quickscan <target>}"
    local out="$OUTDIR/nmap_quick_${target}_$(timestamp).txt"
    echo -e "${GREEN}[+] Quick top-1000 scan on $target${NC}"
    sudo nmap -sS -sV --top-ports 1000 --open -oN "$out" "$target"
    echo -e "${GREEN}[+] Results saved to $out${NC}"
}

cmd_udpscan() {
    local target="${1:?Usage: dt udpscan <target>}"
    local out="$OUTDIR/nmap_udp_${target}_$(timestamp).txt"
    echo -e "${GREEN}[+] UDP top-100 scan on $target${NC}"
    sudo nmap -sU --top-ports 100 -sV --open -oN "$out" "$target"
    echo -e "${GREEN}[+] Results saved to $out${NC}"
}

cmd_vulnscan() {
    local target="${1:?Usage: dt vulnscan <target>}"
    local out="$OUTDIR/nmap_vuln_${target}_$(timestamp).txt"
    echo -e "${GREEN}[+] Vulnerability scan on $target${NC}"
    sudo nmap -sV --script=vuln,exploit,auth -oN "$out" "$target"
    echo -e "${GREEN}[+] Results saved to $out${NC}"
}

cmd_discover() {
    local subnet="${1:?Usage: dt discover <subnet> (e.g. 192.168.1.0/24)}"
    local out="$OUTDIR/discover_$(timestamp).txt"
    echo -e "${GREEN}[+] Host discovery on $subnet${NC}"
    sudo nmap -sn -PR -PA -oN "$out" "$subnet"
    echo -e "${GREEN}[+] Live hosts saved to $out${NC}"
}

cmd_dns() {
    local domain="${1:?Usage: dt dns <domain>}"
    local out="$OUTDIR/dns_${domain}_$(timestamp).txt"
    echo -e "${GREEN}[+] DNS enumeration for $domain${NC}"
    {
        echo "=== WHOIS ==="
        whois "$domain" 2>/dev/null | head -50
        echo -e "\n=== DNS RECORDS ==="
        for type in A AAAA MX NS TXT SOA CNAME SRV; do
            echo "--- $type ---"
            dig +short "$domain" "$type" 2>/dev/null
        done
        echo -e "\n=== ZONE TRANSFER ATTEMPT ==="
        for ns in $(dig +short "$domain" NS); do
            dig axfr "$domain" "@$ns" 2>/dev/null | head -20
        done
        echo -e "\n=== DNSRECON ==="
        dnsrecon -d "$domain" -t std 2>/dev/null | head -30
    } | tee "$out"
    echo -e "${GREEN}[+] DNS results saved to $out${NC}"
}

cmd_osint() {
    local domain="${1:?Usage: dt osint <domain>}"
    local out="$OUTDIR/osint_${domain}_$(timestamp).txt"
    echo -e "${GREEN}[+] Passive OSINT for $domain${NC}"
    {
        echo "=== WHOIS ==="
        whois "$domain" 2>/dev/null
        echo -e "\n=== HTTP HEADERS ==="
        curl -sI "https://$domain" 2>/dev/null
        echo -e "\n=== SSL CERT ==="
        echo | openssl s_client -connect "$domain:443" -servername "$domain" 2>/dev/null | openssl x509 -noout -text 2>/dev/null | head -30
        echo -e "\n=== DNS ==="
        dig +short "$domain" A
        dig +short "$domain" MX
        dig +short "$domain" TXT
        echo -e "\n=== SHODAN (if API key set) ==="
        if command -v shodan &>/dev/null; then
            shodan host "$(dig +short "$domain" A | head -1)" 2>/dev/null | head -30
        else
            echo "shodan CLI not installed"
        fi
    } | tee "$out"
    echo -e "${GREEN}[+] OSINT saved to $out${NC}"
}

# ============================================================
# WIFI COMMANDS
# ============================================================

cmd_wifiscan() {
    echo -e "${GREEN}[+] Scanning nearby WiFi networks...${NC}"
    local iface="${1:-wlan0}"
    sudo iw dev "$iface" scan 2>/dev/null | grep -E "SSID:|BSS |signal:|DS Parameter" | paste - - - - 2>/dev/null || \
    nmcli dev wifi list 2>/dev/null
}

cmd_monitor() {
    local iface="${1:-wlan0}"
    echo -e "${GREEN}[+] Putting $iface into monitor mode${NC}"
    sudo ip link set "$iface" down
    sudo iw "$iface" set monitor control
    sudo ip link set "$iface" up
    echo -e "${GREEN}[+] $iface is now in monitor mode${NC}"
    iw dev "$iface" info
}

cmd_managed() {
    local iface="${1:-wlan0}"
    echo -e "${GREEN}[+] Returning $iface to managed mode${NC}"
    sudo ip link set "$iface" down
    sudo iw "$iface" set type managed
    sudo ip link set "$iface" up
    sudo systemctl restart NetworkManager 2>/dev/null
    echo -e "${GREEN}[+] $iface is back in managed mode${NC}"
}

cmd_capture() {
    local iface="${1:-wlan0}"
    local out="$OUTDIR/capture_$(timestamp).pcapng"
    echo -e "${GREEN}[+] Starting PMKID/handshake capture on $iface${NC}"
    echo -e "${YELLOW}[!] Press Ctrl+C to stop capture${NC}"
    sudo hcxdumptool -i "$iface" -o "$out" --active_beacon --enable_status=15
    echo -e "${GREEN}[+] Capture saved to $out${NC}"
    echo -e "${CYAN}[*] Convert with: dt convert $out${NC}"
}

cmd_targeted() {
    local bssid="${1:?Usage: dt targeted <bssid> [interface]}"
    local iface="${2:-wlan0}"
    local out="$OUTDIR/targeted_${bssid}_$(timestamp).pcapng"
    # Write BSSID to temp filter file (remove colons)
    local bssid_clean=$(echo "$bssid" | tr -d ':' | tr '[:upper:]' '[:lower:]')
    local tmpfilter=$(mktemp)
    echo "$bssid_clean" > "$tmpfilter"
    echo -e "${GREEN}[+] Targeted capture on BSSID $bssid via $iface${NC}"
    echo -e "${YELLOW}[!] Press Ctrl+C to stop${NC}"
    sudo hcxdumptool -i "$iface" -o "$out" --filterlist_ap="$tmpfilter" --filtermode=2 --active_beacon --enable_status=15
    rm -f "$tmpfilter"
    echo -e "${GREEN}[+] Capture saved to $out${NC}"
}

cmd_convert() {
    local pcapng="${1:?Usage: dt convert <capture.pcapng>}"
    local out="${pcapng%.pcapng}.hc22000"
    echo -e "${GREEN}[+] Converting $pcapng to hashcat format${NC}"
    hcxpcapngtool -o "$out" "$pcapng"
    echo -e "${GREEN}[+] Hash file: $out${NC}"
    echo -e "${CYAN}[*] Crack with: dt crack $out${NC}"
}

cmd_crack() {
    local hashfile="${1:?Usage: dt crack <hashfile.hc22000>}"
    echo -e "${GREEN}[+] Cracking with rockyou + master rules${NC}"
    echo -e "${YELLOW}[!] This may take a while on CPU...${NC}"
    hashcat -m 22000 "$hashfile" "$WORDLISTS/rockyou.txt" -r "$RULES/dicktracy-master.rule" --force -O
    echo -e "${GREEN}[+] Check results: hashcat -m 22000 --show $hashfile${NC}"
}

cmd_crackfast() {
    local hashfile="${1:?Usage: dt crackfast <hashfile.hc22000>}"
    echo -e "${GREEN}[+] Quick crack with fast rules${NC}"
    hashcat -m 22000 "$hashfile" "$WORDLISTS/rockyou.txt" -r "$RULES/dicktracy-wifi-fast.rule" --force -O
    echo -e "${GREEN}[+] Check results: hashcat -m 22000 --show $hashfile${NC}"
}

# ============================================================
# WEB COMMANDS
# ============================================================

cmd_dirbust() {
    local url="${1:?Usage: dt dirbust <url>}"
    local out="$OUTDIR/dirbust_$(timestamp).txt"
    local wordlist="$SECLISTS/Discovery/Web-Content/directory-list-2.3-medium.txt"
    [ ! -f "$wordlist" ] && wordlist="$SECLISTS/Discovery/Web-Content/common.txt"
    echo -e "${GREEN}[+] Directory brute-force on $url${NC}"
    if command -v ffuf &>/dev/null; then
        ffuf -u "${url}/FUZZ" -w "$wordlist" -mc 200,301,302,403 -o "$out" -of csv 2>&1
    elif command -v gobuster &>/dev/null; then
        gobuster dir -u "$url" -w "$wordlist" -o "$out" -t 50 2>&1
    elif command -v dirb &>/dev/null; then
        dirb "$url" "$wordlist" -o "$out" 2>&1
    else
        echo -e "${RED}[-] No directory brute-force tool found (ffuf/gobuster/dirb)${NC}"
    fi
    echo -e "${GREEN}[+] Results saved to $out${NC}"
}

cmd_subdomains() {
    local domain="${1:?Usage: dt subdomains <domain>}"
    local out="$OUTDIR/subdomains_${domain}_$(timestamp).txt"
    local wordlist="$SECLISTS/Discovery/DNS/subdomains-top1million-5000.txt"
    echo -e "${GREEN}[+] Subdomain enumeration for $domain${NC}"
    if command -v subfinder &>/dev/null; then
        subfinder -d "$domain" -o "$out" 2>&1
    elif command -v amass &>/dev/null; then
        amass enum -passive -d "$domain" -o "$out" 2>&1
    else
        echo -e "${YELLOW}[*] Using DNS brute-force (slower)${NC}"
        while read -r sub; do
            result=$(dig +short "${sub}.${domain}" A 2>/dev/null)
            [ -n "$result" ] && echo "${sub}.${domain} -> $result" | tee -a "$out"
        done < "$wordlist"
    fi
    echo -e "${GREEN}[+] Subdomains saved to $out${NC}"
}

cmd_headers() {
    local url="${1:?Usage: dt headers <url>}"
    local out="$OUTDIR/headers_$(timestamp).txt"
    echo -e "${GREEN}[+] Security header analysis for $url${NC}"
    {
        echo "=== HTTP HEADERS ==="
        curl -sI "$url"
        echo -e "\n=== SECURITY ANALYSIS ==="
        headers=$(curl -sI "$url")
        for h in "Strict-Transport-Security" "Content-Security-Policy" "X-Frame-Options" "X-Content-Type-Options" "X-XSS-Protection" "Referrer-Policy" "Permissions-Policy"; do
            if echo "$headers" | grep -qi "$h"; then
                echo -e "  [FOUND] $h"
            else
                echo -e "  [MISSING] $h"
            fi
        done
        echo -e "\n=== SERVER INFO ==="
        echo "$headers" | grep -i "server:"
        echo "$headers" | grep -i "x-powered-by:"
    } | tee "$out"
    echo -e "${GREEN}[+] Header analysis saved to $out${NC}"
}

cmd_ssl() {
    local host="${1:?Usage: dt ssl <hostname>}"
    local out="$OUTDIR/ssl_${host}_$(timestamp).txt"
    echo -e "${GREEN}[+] SSL/TLS analysis for $host${NC}"
    if command -v sslscan &>/dev/null; then
        sslscan "$host" | tee "$out"
    elif command -v testssl.sh &>/dev/null; then
        testssl.sh "$host" | tee "$out"
    else
        {
            echo "=== SSL CERT ==="
            echo | openssl s_client -connect "$host:443" -servername "$host" 2>/dev/null | openssl x509 -noout -text 2>/dev/null
            echo -e "\n=== SUPPORTED PROTOCOLS ==="
            for proto in ssl3 tls1 tls1_1 tls1_2 tls1_3; do
                result=$(echo | openssl s_client -connect "$host:443" -"$proto" 2>&1)
                if echo "$result" | grep -q "CONNECTED"; then
                    echo "  $proto: SUPPORTED"
                else
                    echo "  $proto: NOT SUPPORTED"
                fi
            done
        } | tee "$out"
    fi
    echo -e "${GREEN}[+] SSL results saved to $out${NC}"
}

cmd_spider() {
    local url="${1:?Usage: dt spider <url>}"
    local out="$OUTDIR/spider_$(timestamp).txt"
    echo -e "${GREEN}[+] Web spidering $url${NC}"
    if command -v hakrawler &>/dev/null; then
        echo "$url" | hakrawler -d 3 | tee "$out"
    elif command -v gospider &>/dev/null; then
        gospider -s "$url" -d 3 -o "$OUTDIR/spider_$(timestamp)" 2>&1
    else
        wget --spider --force-html -r -l 3 "$url" 2>&1 | grep '^--' | awk '{print $3}' | sort -u | tee "$out"
    fi
    echo -e "${GREEN}[+] Spider results saved to $out${NC}"
}

# ============================================================
# PASSWORD COMMANDS
# ============================================================

cmd_spray() {
    local target="${1:?Usage: dt spray <target> [username]}"
    local user="${2:-admin}"
    local passlist="$SECLISTS/Passwords/Common-Credentials/top-20-common-SSH-passwords.txt"
    [ ! -f "$passlist" ] && passlist="$SECLISTS/Passwords/Common-Credentials/10-million-password-list-top-100.txt"
    local out="$OUTDIR/spray_${target}_$(timestamp).txt"
    echo -e "${GREEN}[+] Password spray on $target (user: $user)${NC}"
    if command -v hydra &>/dev/null; then
        hydra -l "$user" -P "$passlist" "$target" ssh -t 4 -o "$out" 2>&1
    else
        echo -e "${RED}[-] Hydra not found${NC}"
    fi
}

cmd_brute() {
    local service="${1:?Usage: dt brute <service> <target> [username]}"
    local target="${2:?Missing target}"
    local user="${3:-admin}"
    local passlist="$WORDLISTS/rockyou.txt"
    local out="$OUTDIR/brute_${service}_${target}_$(timestamp).txt"
    echo -e "${GREEN}[+] Brute-force $service on $target (user: $user)${NC}"
    if command -v hydra &>/dev/null; then
        hydra -l "$user" -P "$passlist" "$target" "$service" -t 4 -o "$out" 2>&1
    else
        echo -e "${RED}[-] Hydra not found${NC}"
    fi
}

cmd_hashid() {
    local hash="${1:?Usage: dt hashid <hash>}"
    echo -e "${GREEN}[+] Identifying hash type${NC}"
    if command -v hashid &>/dev/null; then
        echo "$hash" | hashid
    elif command -v hash-identifier &>/dev/null; then
        echo "$hash" | hash-identifier
    else
        hashcat --identify "$hash" 2>/dev/null || echo "Install hashid: pip install hashid"
    fi
}

# ============================================================
# UTILITY COMMANDS
# ============================================================

cmd_macchange() {
    local iface="${1:-wlan0}"
    echo -e "${GREEN}[+] Randomizing MAC on $iface${NC}"
    sudo ip link set "$iface" down
    if command -v macchanger &>/dev/null; then
        sudo macchanger -r "$iface"
    else
        local mac=$(printf '%02x:%02x:%02x:%02x:%02x:%02x' $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)) $((RANDOM%256)))
        sudo ip link set "$iface" address "$mac"
        echo "New MAC: $mac"
    fi
    sudo ip link set "$iface" up
}

cmd_loot() {
    echo -e "${GREEN}[+] Loot directory: $OUTDIR${NC}"
    ls -lhrt "$OUTDIR/" 2>/dev/null
    echo -e "\n${CYAN}Total:${NC}"
    du -sh "$OUTDIR/" 2>/dev/null
}

cmd_clean() {
    echo -e "${YELLOW}[!] Cleaning temp files...${NC}"
    rm -f /tmp/dt_* 2>/dev/null
    echo -e "${GREEN}[+] Cleaned${NC}"
}

# ============================================================
# MAIN DISPATCHER
# ============================================================

case "${1:-help}" in
    scan)       shift; cmd_scan "$@" ;;
    quickscan)  shift; cmd_quickscan "$@" ;;
    udpscan)    shift; cmd_udpscan "$@" ;;
    vulnscan)   shift; cmd_vulnscan "$@" ;;
    discover)   shift; cmd_discover "$@" ;;
    dns)        shift; cmd_dns "$@" ;;
    osint)      shift; cmd_osint "$@" ;;
    wifiscan)   shift; cmd_wifiscan "$@" ;;
    capture)    shift; cmd_capture "$@" ;;
    targeted)   shift; cmd_targeted "$@" ;;
    convert)    shift; cmd_convert "$@" ;;
    crack)      shift; cmd_crack "$@" ;;
    crackfast)  shift; cmd_crackfast "$@" ;;
    dirbust)    shift; cmd_dirbust "$@" ;;
    subdomains) shift; cmd_subdomains "$@" ;;
    headers)    shift; cmd_headers "$@" ;;
    ssl)        shift; cmd_ssl "$@" ;;
    spider)     shift; cmd_spider "$@" ;;
    spray)      shift; cmd_spray "$@" ;;
    brute)      shift; cmd_brute "$@" ;;
    hashid)     shift; cmd_hashid "$@" ;;
    monitor)    shift; cmd_monitor "$@" ;;
    managed)    shift; cmd_managed "$@" ;;
    macchange)  shift; cmd_macchange "$@" ;;
    loot)       cmd_loot ;;
    clean)      cmd_clean ;;
    help|*)     help_menu ;;
esac
