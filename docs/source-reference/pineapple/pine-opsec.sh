#!/bin/bash
# OPSEC hardening for Pineapple — MAC rotation, DNS encryption, tunnel lockdown
PINE="root@100.120.41.2"
PASS="Abby760*"
SSH="sshpass -p '$PASS' ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 $PINE"

ACTION="${1:-status}"

case "$ACTION" in
  mac-rotate)
    echo "[*] Rotating MAC addresses on all interfaces..."
    eval $SSH '
      ip link set wlan0 down
      macchanger -r wlan0
      ip link set wlan0 up
      if ip link show wlan1 > /dev/null 2>&1; then
        ip link set wlan1 down
        macchanger -r wlan1
        ip link set wlan1 up
      fi
      echo "[+] MACs rotated"
      ip link show wlan0 | grep ether
      ip link show wlan1 2>/dev/null | grep ether
    '
    ;;
  dns-encrypt)
    echo "[*] Setting DNS to encrypted resolvers..."
    eval $SSH '
      uci set dhcp.@dnsmasq[0].server="1.1.1.1"
      uci add_list dhcp.@dnsmasq[0].server="9.9.9.9"
      uci set dhcp.@dnsmasq[0].noresolv="1"
      uci commit dhcp
      /etc/init.d/dnsmasq restart
      echo "[+] DNS set to Cloudflare + Quad9"
    '
    ;;
  exit-node)
    echo "[*] Routing all laptop traffic through Pineapple exit node..."
    sudo tailscale set --exit-node=100.120.41.2
    echo "[+] Traffic now routes through Pineapple"
    echo "[*] Your public IP is now:"
    curl -s ifconfig.me
    echo ""
    ;;
  exit-node-off)
    echo "[*] Disabling exit node routing..."
    sudo tailscale set --exit-node=
    echo "[+] Direct internet restored"
    ;;
  lockdown)
    echo "[*] Full OPSEC lockdown..."
    $0 mac-rotate
    $0 dns-encrypt
    eval $SSH '
      # Disable WPS
      uci set wireless.@wifi-iface[0].wps_pushbutton="0" 2>/dev/null
      # Disable open SSID
      uci set wireless.@wifi-iface[0].disabled="1" 2>/dev/null
      uci commit wireless
      wifi reload
      # Firewall: drop WAN input
      iptables -P INPUT DROP 2>/dev/null
      iptables -A INPUT -i lo -j ACCEPT
      iptables -A INPUT -i br-lan -j ACCEPT
      iptables -A INPUT -i tailscale0 -j ACCEPT
      iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
      echo "[+] Firewall locked: LAN + Tailscale only"
    '
    echo "[+] Full lockdown complete"
    ;;
  status)
    echo "[*] Current OPSEC status..."
    eval $SSH '
      echo "WAN MAC: $(ip link show eth0.2 | grep ether | awk "{print \$2}")"
      echo "WLAN0 MAC: $(ip link show wlan0 | grep ether | awk "{print \$2}")"
      echo "DNS servers: $(uci get dhcp.@dnsmasq[0].server 2>/dev/null)"
      echo "Tailscale: $(tailscale status | head -1)"
      echo "Firewall policy: $(iptables -L INPUT | head -1)"
    '
    ;;
  *)
    echo "Usage: $0 {status|mac-rotate|dns-encrypt|exit-node|exit-node-off|lockdown}"
    ;;
esac
