#!/bin/bash
set -e

CONFIG="/home/gringo/.openclaw/openclaw.json"
TOKEN="8706909962:AAF1MoBdKkYbViN4xo-hezF8SxSa6ODjNWY"

echo "=== Checking current Telegram bindings ==="
python3 << PY
import json

with open('$CONFIG') as f:
    config = json.load(f)

# Show current bindings structure
bindings = config.get('bindings', [])
for b in bindings:
    if b.get('platform') == 'telegram' or 'telegram' in str(b):
        agent = b.get('agent', b.get('id', '?'))
        tok = b.get('token', b.get('credentials',{}).get('token','?'))
        # Mask token for display
        masked = tok[:8] + '...' + tok[-4:] if len(str(tok)) > 12 else tok
        print(f"  {agent} -> {masked}")

print(f"\nTotal bindings: {len(bindings)}")
PY

echo ""
echo "=== Adding Big Mamma binding ==="
python3 << PY
import json, os

with open('$CONFIG') as f:
    config = json.load(f)

bindings = config.get('bindings', [])

# Remove any existing paperchase binding
bindings = [b for b in bindings if b.get('agent') != 'paperchase']

# Check if bigmamma binding exists
exists = any(b.get('agent') == 'bigmamma' for b in bindings)

if not exists:
    binding = {
        "platform": "telegram",
        "agent": "bigmamma",
        "token": "$TOKEN"
    }
    bindings.append(binding)
    config['bindings'] = bindings
    
    with open('$CONFIG', 'w') as f:
        json.dump(config, f, indent=2)
    os.chmod('$CONFIG', 0o600)
    print(f"Added Big Mamma Telegram binding")
    print(f"Total bindings: {len(bindings)}")
else:
    # Update existing
    for b in bindings:
        if b.get('agent') == 'bigmamma':
            b['token'] = '$TOKEN'
    config['bindings'] = bindings
    with open('$CONFIG', 'w') as f:
        json.dump(config, f, indent=2)
    os.chmod('$CONFIG', 0o600)
    print("Updated existing Big Mamma binding")
PY

echo ""
echo "=== Restarting gateway ==="
systemctl --user restart openclaw-gateway
sleep 3
systemctl --user status openclaw-gateway 2>&1 | head -5

echo ""
echo "=== Verifying bot is responding ==="
# Quick check via Telegram API
curl -s "https://api.telegram.org/bot$TOKEN/getMe" | python3 -c "
import json,sys
d=json.load(sys.stdin)
if d.get('ok'):
    bot = d['result']
    print(f'Bot: @{bot[\"username\"]}')
    print(f'Name: {bot[\"first_name\"]}')
    print(f'ID: {bot[\"id\"]}')
else:
    print(f'Error: {d}')
"
