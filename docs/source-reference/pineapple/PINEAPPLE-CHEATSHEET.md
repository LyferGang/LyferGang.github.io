# WiFi Pineapple for Dummies — Complete Field Guide
## Your Pineapple: GL.iNet Mango + OpenWrt 19.07.7 + Extroot (107GB SD)

---

## 1. THE BASICS — What You Actually Have

```
YOUR SETUP:
┌─────────────────────────────────────────┐
│  WiFi Pineapple (GL.iNet Mango)         │
│                                         │
│  Radio 0 (wlan0) — MT76x8 internal      │
│    └─ AP mode: serves your WiFi         │
│    └─ 2.4GHz, Channel 11                │
│                                         │
│  Radio 1 (wlan1) — AR9271 USB adapter   │
│    └─ Monitor mode: listens to the air  │
│    └─ 2.4GHz (supports 5GHz too)        │
│                                         │
│  eth0.2 — WAN (internet uplink)         │
│  br-lan — LAN bridge (172.16.42.0/24)   │
│  tailscale0 — Mesh VPN (100.120.41.2)   │
│                                         │
│  SD Card: 107GB at /sd                  │
│    /sd/captures/    — pcap files        │
│    /sd/handshakes/  — WPA hashes        │
│    /sd/recon/       — scan data         │
│    /sd/loot/        — extracted data    │
└─────────────────────────────────────────┘
```

## 2. SSH ACCESS

```bash
# Local (on same WiFi)
ssh root@172.16.42.1

# From ANYWHERE via Tailscale
ssh root@100.120.41.2

# Password: Abby760*
# Web dashboard: http://172.16.42.1 (LuCI)
```

## 3. MONITOR MODE — The Foundation of Everything

Monitor mode = your radio listens to ALL WiFi traffic in the air,
not just traffic meant for you. Like a police scanner for WiFi.

```bash
# Enable monitor mode on wlan1
ip link set wlan1 down
iw dev wlan1 set type monitor
ip link set wlan1 up

# Verify
iw dev wlan1 info | grep type
# Should say: type monitor

# Disable (back to normal)
ip link set wlan1 down
iw dev wlan1 set type managed
ip link set wlan1 up
```

**WHY wlan1?** — wlan0 is your AP (keeps you connected). wlan1 is the
USB adapter dedicated to scanning. Never put wlan0 in monitor mode or
you lose your own WiFi.

## 4. PASSIVE RECON — Just Listening (Legal Everywhere)

### 4a. Airodump-ng — See All Networks

```bash
# Basic scan — see everything around you
airodump-ng wlan1

# What you see:
# BSSID              PWR  CH  ENC   ESSID
# AA:BB:CC:DD:EE:FF  -45  6   WPA2  "HomeNetwork"
# 11:22:33:44:55:66  -70  1   OPN   "FreeWiFi"
#
# PWR = signal strength (-30 = very close, -80 = far away)
# CH  = channel the network is on
# ENC = encryption type (OPN=open, WEP=weak, WPA/WPA2=standard)

# Save results to file
airodump-ng wlan1 --write /sd/recon/scan --output-format csv,pcap

# Scan specific channel
airodump-ng wlan1 --channel 6

# Scan both bands
airodump-ng wlan1 --band abg
```

### 4b. hcxdumptool — Smarter Passive Capture

```bash
# Passive-only mode (stealth, no transmitting)
hcxdumptool -i wlan1 -o /sd/captures/passive.pcapng \
  --disable_deauthentication \
  --disable_proberequest \
  --disable_association \
  --disable_reassociation

# This captures:
# - Beacon frames (network names, encryption types)
# - Probe requests (devices looking for networks)
# - EAPOL handshakes (if someone connects while you listen)
# - PMKIDs (some routers broadcast these freely)
```

### 4c. tcpdump — Raw Packet Capture

```bash
# Capture all traffic on your LAN
tcpdump -i br-lan -w /sd/captures/lan.pcap

# Capture only DNS queries (see what sites people visit)
tcpdump -i br-lan -n port 53

# Capture only HTTP traffic
tcpdump -i br-lan -A port 80

# Capture with size limit (100MB max file)
tcpdump -i br-lan -w /sd/captures/lan.pcap -C 100
```

## 5. NETWORK SCANNING — Mapping What's There

```bash
# Quick scan — what's alive on the network
nmap -sn 172.16.42.0/24

# Service scan — what's running on a host
nmap -sV 172.16.42.100

# Full scan — OS detection, scripts, everything
nmap -sV -sC -O -A 172.16.42.100

# Scan for common vulnerabilities
nmap --script vuln 172.16.42.100

# Save results
nmap -sV -oN /sd/recon/nmap_results.txt 172.16.42.0/24
```

## 6. PROCESSING CAPTURES — Turning Data Into Intelligence

```bash
# Convert pcapng to hashcat format (for password cracking)
hcxpcapngtool \
  -o /sd/handshakes/hashes.22000 \
  -E /sd/recon/essids.txt \
  -I /sd/recon/identities.txt \
  /sd/captures/passive.pcapng

# What comes out:
# hashes.22000    — WPA/WPA2 password hashes (hashcat mode 22000)
# essids.txt      — All network names seen
# identities.txt  — Device identities found

# Analyze airodump CSV
cat /sd/recon/scan-01.csv | head -30

# Read pcap summary
tcpdump -r /sd/captures/lan.pcap -q | head -50

# Extract DNS queries from capture
tcpdump -r /sd/captures/lan.pcap -n port 53 | grep 'A?'

# Find cleartext passwords in capture
tcpdump -r /sd/captures/lan.pcap -A | grep -i 'pass\|user\|login'
```

## 7. MAC SPOOFING — Changing Your Identity

```bash
# See current MAC
macchanger -s wlan1

# Random MAC
ip link set wlan1 down
macchanger -r wlan1
ip link set wlan1 up

# Specific vendor (Samsung = blend in)
macchanger -m 8C:F5:A3:XX:XX:XX wlan1

# Restore original
macchanger -p wlan1

# WHY? Every WiFi adapter has a unique MAC address.
# If you're scanning, your MAC gets logged.
# Change it = you're invisible.
```

## 8. OPSEC HARDENING — Protecting Yourself

```bash
# Run the OPSEC script
~/.openclaw/scripts/pine opsec lockdown

# Or manually:

# 1. Rotate MACs on all interfaces
macchanger -r wlan0
macchanger -r wlan1

# 2. Encrypt DNS (stop ISP from seeing your queries)
uci set dhcp.@dnsmasq[0].server="1.1.1.1"
uci add_list dhcp.@dnsmasq[0].server="9.9.9.9"
uci set dhcp.@dnsmasq[0].noresolv="1"
uci commit dhcp
/etc/init.d/dnsmasq restart

# 3. Route all traffic through Tailscale exit node
# From laptop:
sudo tailscale set --exit-node=100.120.41.2

# 4. Firewall — only allow LAN + Tailscale
iptables -P INPUT DROP
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -i br-lan -j ACCEPT
iptables -A INPUT -i tailscale0 -j ACCEPT
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 5. Hide your AP SSID
uci set wireless.@wifi-iface[0].hidden="1"
uci commit wireless
wifi reload
```

## 9. YOUR SCRIPTS — Pre-Built Automation

All scripts are in: `~/.openclaw/workspace/dicktracy/pineapple-scripts/`

```bash
# Master control (from laptop)
~/.openclaw/scripts/pine status        # Dashboard
~/.openclaw/scripts/pine recon 60      # Passive scan (60 seconds)
~/.openclaw/scripts/pine capture br-lan 120  # Packet capture
~/.openclaw/scripts/pine opsec lockdown      # Full OPSEC
~/.openclaw/scripts/pine monitor-on    # Enable monitor mode
~/.openclaw/scripts/pine monitor-off   # Disable monitor mode
~/.openclaw/scripts/pine scan-live     # Live airodump (interactive)
~/.openclaw/scripts/pine shell         # SSH into Pineapple

# Analysis (from laptop)
~/.openclaw/scripts/pine-analyze pull              # Pull all data
~/.openclaw/scripts/pine-analyze list              # List captures
~/.openclaw/scripts/pine-analyze convert file.pcapng  # To hashcat
~/.openclaw/scripts/pine-analyze pcap file.pcap    # Analyze traffic
~/.openclaw/scripts/pine-analyze csv scan.csv      # Analyze networks
~/.openclaw/scripts/pine-analyze nmap-scan 192.168.1.0/24  # Nmap
~/.openclaw/scripts/pine-analyze netmap            # Map local net

# Stealth recon (from laptop)
~/.openclaw/workspace/dicktracy/pineapple-scripts/pine-stealth-recon.sh 120
```

## 10. TAILSCALE MESH — Your Secret Weapon

```
┌─────────┐     ┌───────────┐     ┌──────────┐
│ Laptop  │◄───►│ Pineapple │◄───►│  Phone   │
│ (fyl)   │     │           │     │(samsung) │
│ .102.1  │     │ .41.2     │     │ .36.31   │
└─────────┘     └───────────┘     └──────────┘
     All connected via encrypted WireGuard tunnel
     Works from ANYWHERE with internet
```

```bash
# Check mesh status
tailscale status

# SSH to Pineapple from anywhere
ssh root@100.120.41.2

# Use Pineapple as VPN exit node (all your traffic goes through it)
sudo tailscale set --exit-node=100.120.41.2

# Stop using exit node
sudo tailscale set --exit-node=
```

## 11. USB TETHERING — Mobile Internet

```
Phone (USB cable) → Pineapple → Internet
No hotspot data plan needed (most carriers don't meter USB tether)
```

```bash
# Plug phone in via USB, enable USB tethering on phone
# A new interface appears (usually usb0)
ip link show | grep usb

# Set it as WAN
uci set network.wan.ifname='usb0'
uci commit network
/etc/init.d/network restart
```

## 12. COMMON WORKFLOWS

### "I just got to a new location, what do I do?"

```bash
# 1. Connect to available WiFi (phone hotspot or local)
# 2. SSH in
ssh root@100.120.41.2

# 3. OPSEC first
macchanger -r wlan1

# 4. Quick passive scan (30 seconds)
ip link set wlan1 down
iw dev wlan1 set type monitor
ip link set wlan1 up
timeout 30 airodump-ng wlan1 --write /sd/recon/location_$(date +%Y%m%d)

# 5. Review what you found
cat /sd/recon/location_$(date +%Y%m%d)-01.csv

# 6. Restore
ip link set wlan1 down
iw dev wlan1 set type managed
ip link set wlan1 up
```

### "I want to capture traffic on my own network"

```bash
# Capture everything on LAN for 5 minutes
tcpdump -i br-lan -w /sd/captures/mynet.pcap &
sleep 300
kill %1

# Analyze
tcpdump -r /sd/captures/mynet.pcap -n | head -50
tcpdump -r /sd/captures/mynet.pcap -n port 53  # DNS queries
tcpdump -r /sd/captures/mynet.pcap -A port 80   # HTTP traffic
```

### "I want to see what devices are near me"

```bash
# Monitor mode captures probe requests from all nearby phones/laptops
# Every device constantly broadcasts "Hey, is MyHomeWifi here?"
# These probes reveal:
#   - Device MAC address
#   - Networks the device has connected to before
#   - Device type (from MAC vendor OUI)

hcxdumptool -i wlan1 -o /sd/captures/probes.pcapng \
  --disable_deauthentication \
  --disable_association

# Process
hcxpcapngtool -E /sd/recon/essids.txt \
  -I /sd/recon/identities.txt \
  /sd/captures/probes.pcapng
```

## 13. UNDERSTANDING THE TOOLS

| Tool | What It Does | When To Use |
|------|-------------|-------------|
| airodump-ng | Scans for WiFi networks + clients | First step — see what's around |
| aireplay-ng | Injects packets (deauth, replay) | Active attacks (need auth) |
| aircrack-ng | Cracks WEP/WPA keys from captures | After capturing handshakes |
| hcxdumptool | Smart capture (PMKID + EAPOL) | Better than airodump for captures |
| hcxpcapngtool | Converts captures to hash formats | Processing step before cracking |
| tcpdump | Raw packet capture/analysis | Traffic analysis on your network |
| nmap | Network/port/service scanner | Mapping hosts and services |
| reaver | WPS PIN brute force | Against WPS-enabled routers |
| bully | WPS PIN brute force (alternative) | When reaver doesn't work |
| mdk4 | WiFi stress testing | Beacon flood, auth flood, etc |
| macchanger | Change MAC address | OPSEC — hide your identity |
| tailscale | Mesh VPN | Remote access from anywhere |

## 14. KEY CONCEPTS

**Handshake** — When a device connects to WPA/WPA2 WiFi, there's a
4-way handshake. Capture it = you can try to crack the password offline.

**PMKID** — Some routers leak a hash in the first message of the
handshake. You don't even need a client to connect — just ask the
router and it gives you the hash. hcxdumptool captures these.

**Probe Request** — Your phone constantly yells "Is Starbucks_WiFi
here? Is HomeNetwork here?" to every network it ever connected to.
This reveals your history and location patterns.

**Beacon Frame** — Routers broadcast "I'm here! My name is X, I use
WPA2, I'm on channel 6" 10 times per second. This is what airodump
reads.

**Monitor Mode** — Normal WiFi: you only see traffic for YOUR network.
Monitor mode: you see ALL traffic on the channel. Like removing
blinders.

**Channel** — WiFi uses channels 1-14 (2.4GHz) and 36-165 (5GHz).
You can only listen to one channel at a time (unless hopping).
Airodump hops automatically.

**OUI** — First 3 bytes of a MAC address identify the manufacturer.
8C:F5:A3 = Samsung. You can spoof this to look like a normal phone.

**BSSID** — The MAC address of the access point (router).
**ESSID** — The network name ("Starbucks", "HomeNetwork").
**Station** — A client device (phone, laptop) connected to a network.

## 15. FILE LOCATIONS ON YOUR PINEAPPLE

```
/sd/captures/     — Raw packet captures (.pcap, .pcapng)
/sd/handshakes/   — Extracted hashes (.22000 for hashcat)
/sd/recon/        — Scan results, ESSIDs, identities
/sd/loot/         — Extracted data (creds, keys, etc.)
/etc/config/      — OpenWrt system configuration
/var/lib/tailscale/ — Tailscale state
/usr/bin/          — Tool binaries
/opt/tailscale/    — Tailscale installation
```

## 16. TROUBLESHOOTING

```bash
# "Monitor mode won't enable"
airmon-ng check kill    # Kill interfering processes
ip link set wlan1 down
iw dev wlan1 set type monitor
ip link set wlan1 up

# "Can't SSH into Pineapple"
# Try local IP first
ssh root@172.16.42.1
# Then Tailscale
ssh root@100.120.41.2
# Check if Tailscale is running
tailscale status

# "Tailscale won't start"
modprobe tun            # Load TUN module
/etc/init.d/tailscale restart

# "SD card not mounted"
mount /dev/sda1 /sd

# "No internet on Pineapple"
ping 8.8.8.8            # Test connectivity
cat /etc/resolv.conf     # Check DNS
ip route                 # Check default gateway

# "Airodump shows no networks"
# Make sure wlan1 is in monitor mode
iw dev wlan1 info | grep type
# Try different channel
airodump-ng wlan1 --channel 6
```
