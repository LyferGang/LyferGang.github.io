#!/bin/bash
set -e

BOT_TOKEN="8706909962:AAF1MoBdKkYbViN4xo-hezF8SxSa6ODjNWY"

echo "=== 1. Add token to .env ==="
grep -q "TELEGRAM_BIGMAMMA_BOT_TOKEN" /home/gringo/.openclaw/.env 2>/dev/null && echo "Already in .env" || {
  echo "" >> /home/gringo/.openclaw/.env
  echo "# Big Mamma bot token (personal - girlfriend)" >> /home/gringo/.openclaw/.env
  echo "TELEGRAM_BIGMAMMA_BOT_TOKEN=$BOT_TOKEN" >> /home/gringo/.openclaw/.env
  chmod 600 /home/gringo/.openclaw/.env
  echo "Token added to .env"
}

echo "=== 2. Fix account config to use env var ==="
python3 << 'PY'
import json, os

with open("/home/gringo/.openclaw/openclaw.json") as f:
    config = json.load(f)

accts = config["channels"]["telegram"]["accounts"]

# Remove old paperchase account if still there
if "paperchase" in accts:
    del accts["paperchase"]
    print("Removed old paperchase account")

# Fix bigmamma account with proper format (match other accounts)
accts["bigmamma"] = {
    "enabled": True,
    "botToken": "${TELEGRAM_BIGMAMMA_BOT_TOKEN}",
    "name": "Big Mamma",
    "dmPolicy": "open",
    "allowFrom": ["*"]
}

config["channels"]["telegram"]["accounts"] = accts

with open("/home/gringo/.openclaw/openclaw.json", "w") as f:
    json.dump(config, f, indent=2)
os.chmod("/home/gringo/.openclaw/openclaw.json", 0o600)
print("Big Mamma account configured correctly")
print(f"Total accounts: {len(accts)}")
PY

echo ""
echo "=== 3. Restart gateway ==="
systemctl --user restart openclaw-gateway
sleep 4
systemctl --user status openclaw-gateway 2>&1 | head -6

echo ""
echo "=== 4. Quick health check ==="
journalctl --user -u openclaw-gateway -n 5 --no-pager 2>/dev/null | grep -i "error\|ready\|listen\|started" | tail -3
