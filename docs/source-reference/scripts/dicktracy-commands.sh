#!/bin/bash
echo "=== DICK TRACY — TELEGRAM COMMAND MENU ==="
DT_TOKEN="8602674322:AAGFnEU2Msq-N9HpCzfNySU8xOUyV-zVF9o"

# Build the commands JSON — these show in the Telegram "/" menu
COMMANDS='[
  {"command":"lockdown","description":"Full OPSEC lockdown — TOR + MAC spoof + DNS + hostname"},
  {"command":"tor","description":"Connect to TOR network (anonymous browsing)"},
  {"command":"toroff","description":"Disconnect from TOR, restore real IP"},
  {"command":"darkweb","description":"Search .onion sites via Ahmia/Torch (usage: /darkweb <query>)"},
  {"command":"spoof","description":"Randomize MAC address on network interface"},
  {"command":"audit","description":"Full security audit — IPs, MAC, DNS, ports, permissions"},
  {"command":"scan","description":"Nmap scan a target (usage: /scan <ip/domain>)"},
  {"command":"recon","description":"Full recon on a target — WHOIS, DNS, subdomains, ports"},
  {"command":"sherlock","description":"Hunt username across 300+ sites (usage: /sherlock <username>)"},
  {"command":"harvest","description":"theHarvester OSINT — emails, subdomains (usage: /harvest <domain>)"},
  {"command":"lazagne","description":"Extract stored credentials from local system"},
  {"command":"linpeas","description":"Linux privilege escalation scan (PEASS-ng)"},
  {"command":"winpeas","description":"Windows privilege escalation scan (PEASS-ng)"},
  {"command":"payload","description":"List or generate BadUSB/DuckyScript payloads"},
  {"command":"wifigrab","description":"Deploy WiFi password grabber payload"},
  {"command":"sysrecon","description":"Deploy system recon payload → Discord exfil"},
  {"command":"revshell","description":"Generate reverse shell payload (usage: /revshell <ip> <port>)"},
  {"command":"persist","description":"Deploy persistence payload (registry + scheduled task)"},
  {"command":"defenderoff","description":"Generate Defender disable payload (requires admin)"},
  {"command":"exfil","description":"Send data to Discord webhook for exfiltration"},
  {"command":"seclist","description":"Search SecLists (passwords, usernames, wordlists)"},
  {"command":"hashcrack","description":"Crack a hash (usage: /hashcrack <hash>)"},
  {"command":"portscan","description":"Quick port scan (usage: /portscan <target>)"},
  {"command":"dnsrecon","description":"DNS enumeration on a domain"},
  {"command":"sslcheck","description":"Check SSL/TLS certificate details"},
  {"command":"vulnscan","description":"Vulnerability scan using available tools"},
  {"command":"whois","description":"WHOIS lookup (usage: /whois <domain>)"},
  {"command":"geoip","description":"Geolocate an IP address"},
  {"command":"headers","description":"Grab HTTP headers from a URL"},
  {"command":"status","description":"System status — TOR, MAC, IP, DNS, gateway"},
  {"command":"opsec","description":"Show current OPSEC level and checklist"},
  {"command":"cheatsheet","description":"Quick reference for all tools and aliases"},
  {"command":"help","description":"Show all Dick Tracy commands and usage"}
]'

# Set commands via Telegram Bot API
RESULT=$(curl -s -X POST "https://api.telegram.org/bot${DT_TOKEN}/setMyCommands" \
  -H "Content-Type: application/json" \
  -d "{\"commands\": ${COMMANDS}}")

echo "$RESULT" | python3 -c "
import sys,json
d = json.load(sys.stdin)
if d.get('ok'):
    print('  ✓ 33 custom commands registered')
else:
    print(f'  ERROR: {d.get(\"description\",\"unknown\")}')
" 2>/dev/null

# Also set the bot description and about
echo ""
echo "--- Updating bot profile ---"

# Short description (shown in bot profile)
curl -s -X POST "https://api.telegram.org/bot${DT_TOKEN}/setMyShortDescription" \
  -d "short_description=Red Team AI — OPSEC, OSINT, pentesting, payload generation. Owner-only." | python3 -c "import sys,json; print('  ✓ Short description set' if json.load(sys.stdin).get('ok') else '  ✗ Failed')" 2>/dev/null

# Full description (shown when user opens chat for first time)
curl -s -X POST "https://api.telegram.org/bot${DT_TOKEN}/setMyDescription" \
  -d "description=Dick Tracy (Chuy) — Red Team & Security Operations Bot.

Arsenal: TOR integration, MAC spoofing, Nmap scanning, OSINT (Sherlock, theHarvester), privilege escalation (PEASS-ng), credential extraction (LaZagne), BadUSB/DuckyScript payloads, dark web search, full Kali Linux access.

Owner-only. OPSEC first. Always." | python3 -c "import sys,json; print('  ✓ Full description set' if json.load(sys.stdin).get('ok') else '  ✗ Failed')" 2>/dev/null

# Verify
echo ""
echo "--- Verification ---"
curl -s "https://api.telegram.org/bot${DT_TOKEN}/getMyCommands" | python3 -c "
import sys,json
cmds = json.load(sys.stdin).get('result',[])
print(f'  Commands registered: {len(cmds)}')
for c in cmds:
    print(f'  /{c[\"command\"]:15s} {c[\"description\"]}')
" 2>/dev/null

echo ""
echo "=== DONE ==="
