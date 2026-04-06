#!/bin/bash
# Pineapple Extroot + Full Module Install
# Usage: ./pineapple-extroot-setup.sh
# Requires: USB drive plugged into Pineapple hub

PASS="Abby760*"
SSH="sshpass -p '$PASS' ssh -o StrictHostKeyChecking=no root@172.16.42.1"

echo "=== PINEAPPLE EXTROOT + MODULE SETUP ==="

# Step 1: Find the USB drive
echo "--- Step 1: Finding USB storage device ---"
DEV=$(eval $SSH "ls /dev/sd[a-z] 2>/dev/null | grep -v 'mtdblock' | head -1" 2>/dev/null)
# Check for real block devices (not symlinks to mtdblock)
REAL_DEV=$(eval $SSH "for d in /dev/sd?; do [ -b \"\$d\" ] && readlink -f \"\$d\" | grep -v mtdblock && break; done" 2>/dev/null)

if [ -z "$REAL_DEV" ]; then
  echo "  ERROR: No USB drive found. Plug one in and re-run."
  echo "  Checking what's connected..."
  eval $SSH "lsusb; ls -la /dev/sd* 2>/dev/null"
  exit 1
fi
echo "  Found: $REAL_DEV"

# Step 2: Partition and format
echo "--- Step 2: Partitioning $REAL_DEV ---"
eval $SSH "
# Unmount if mounted
umount ${REAL_DEV}1 2>/dev/null
umount ${REAL_DEV}2 2>/dev/null

# Create partition table: small swap + rest as ext4
echo -e 'o\nn\np\n1\n\n+256M\nn\np\n2\n\n\nt\n1\n82\nw' | fdisk $REAL_DEV 2>/dev/null

sleep 2

# Format
mkswap ${REAL_DEV}1
mkfs.ext4 -L extroot ${REAL_DEV}2
"
echo "  Done"

# Step 3: Copy overlay to USB
echo "--- Step 3: Copying overlay to USB ---"
eval $SSH "
mkdir -p /mnt/extroot
mount ${REAL_DEV}2 /mnt/extroot
# Copy current overlay contents
cp -a /overlay/. /mnt/extroot/
ls -la /mnt/extroot/
"
echo "  Overlay copied"

# Step 4: Configure fstab
echo "--- Step 4: Configuring fstab for extroot ---"
eval $SSH "
# Get UUID of new partition
SWAP_UUID=\$(block info ${REAL_DEV}1 2>/dev/null | grep -o 'UUID=\"[^\"]*\"' | head -1)
EXT_UUID=\$(block info ${REAL_DEV}2 2>/dev/null | grep -o 'UUID=\"[^\"]*\"' | head -1)

# If block info doesn't work, use device path directly
if [ -z \"\$EXT_UUID\" ]; then
  EXT_TARGET=\"${REAL_DEV}2\"
  SWAP_TARGET=\"${REAL_DEV}1\"
else
  EXT_TARGET=\$(echo \$EXT_UUID | tr -d 'UUID=\"')
  SWAP_TARGET=\$(echo \$SWAP_UUID | tr -d 'UUID=\"')
fi

# Write fstab config
cat > /etc/config/fstab << 'FSTAB'
config global
    option anon_swap '0'
    option anon_mount '0'
    option auto_swap '1'
    option auto_mount '1'
    option delay_root '5'
    option check_fs '0'

FSTAB

# Add swap
uci set fstab.swap=swap
uci set fstab.swap.device='${REAL_DEV}1'
uci set fstab.swap.enabled='1'

# Add extroot overlay
uci set fstab.overlay=mount
uci set fstab.overlay.target='/overlay'
uci set fstab.overlay.device='${REAL_DEV}2'
uci set fstab.overlay.fstype='ext4'
uci set fstab.overlay.options='rw,sync'
uci set fstab.overlay.enabled='1'
uci set fstab.overlay.enabled_fsck='0'
uci commit fstab

cat /etc/config/fstab
"
echo "  Fstab configured"

# Step 5: Unmount and reboot
echo "--- Step 5: Rebooting Pineapple ---"
eval $SSH "umount /mnt/extroot; sync; reboot" 2>/dev/null
echo "  Rebooting... wait 60 seconds"
sleep 60

# Step 6: Verify extroot
echo "--- Step 6: Verifying extroot ---"
eval $SSH "df -h; echo '---'; mount | grep overlay"
echo ""

# Step 7: Enable swap
echo "--- Step 7: Enabling swap ---"
eval $SSH "swapon ${REAL_DEV}1 2>/dev/null; free -m"

# Step 8: Install all Pineapple modules
echo "--- Step 8: Installing Pineapple modules ---"
eval $SSH "
opkg update 2>&1 | tail -1

# Core dependencies
opkg install python3 python3-pip python3-logging nano curl 2>&1 | grep -E 'Installing|already'

# Pineapple modules from community repo
opkg install pineapple-modules-evilportal 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-cabinet 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-papers 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-httpeek 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-occupineapple 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-portalauth 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-mdk4 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-pmkidattack 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-wps 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-nmap 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-responder 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-tcpdump 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-dnsspoof 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-urlsnarf 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-sslsplit 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-ettercap 2>&1 | grep -E 'Installing|already|Unknown'
opkg install pineapple-modules-handshakes 2>&1 | grep -E 'Installing|already|Unknown'

# If community modules not available, install raw tools
opkg install mdk4 nmap tcpdump ettercap 2>&1 | grep -E 'Installing|already|Unknown'
opkg install aircrack-ng reaver hostapd-utils 2>&1 | grep -E 'Installing|already|Unknown'
opkg install hcxtools hcxdumptool 2>&1 | grep -E 'Installing|already|Unknown'
opkg install dsniff macchanger nbtscan netcat 2>&1 | grep -E 'Installing|already|Unknown'

echo ''
echo '=== INSTALLED PACKAGES ==='
opkg list-installed | wc -l
echo 'total packages'
echo ''
echo '=== STORAGE ==='
df -h
echo ''
echo '=== MEMORY ==='
free -m
"

echo ""
echo "=== EXTROOT + MODULE INSTALL COMPLETE ==="
echo "Rerun if modules failed — some need extroot space first."
