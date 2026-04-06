#!/bin/bash
set -e

BOT_TOKEN="8706909962:AAF1MoBdKkYbViN4xo-hezF8SxSa6ODjNWY"

echo "=== 1. Fix binding in openclaw.json ==="
python3 << 'PY'
import json, os

with open('/home/gringo/.openclaw/openclaw.json') as f:
    config = json.load(f)

bindings = config['bindings']

# Remove the broken binding
bindings = [b for b in bindings if not (b.get('platform') == 'telegram' and b.get('agent') == 'bigmamma')]

# Also remove any old paperchase binding
old_paperchase = [b for b in bindings if b.get('agentId') == 'paperchase']
bindings = [b for b in bindings if b.get('agentId') != 'paperchase']

# Add correct Big Mamma binding
bindings.append({
    "agentId": "bigmamma",
    "match": {
        "channel": "telegram",
        "accountId": "bigmamma"
    }
})

config['bindings'] = bindings

with open('/home/gringo/.openclaw/openclaw.json', 'w') as f:
    json.dump(config, f, indent=2)
os.chmod('/home/gringo/.openclaw/openclaw.json', 0o600)

print(f"Fixed. Total bindings: {len(bindings)}")
if old_paperchase:
    print(f"Removed {len(old_paperchase)} old paperchase binding(s)")
PY

echo ""
echo "=== 2. Check channels.telegram for account config ==="
python3 << 'PY'
import json
with open('/home/gringo/.openclaw/openclaw.json') as f:
    config = json.load(f)
channels = config.get('channels', {}).get('telegram', {})
print(json.dumps(channels, indent=2)[:1000])
PY

echo ""
echo "=== 3. Add bigmamma telegram account ==="
python3 << PY
import json, os

with open('/home/gringo/.openclaw/openclaw.json') as f:
    config = json.load(f)

tg = config.get('channels', {}).get('telegram', {})
accounts = tg.get('accounts', tg.get('bots', {}))

# Check if accounts is a dict or list
if isinstance(accounts, dict):
    accounts['bigmamma'] = {"token": "$BOT_TOKEN"}
    if 'accounts' in tg:
        tg['accounts'] = accounts
    elif 'bots' in tg:
        tg['bots'] = accounts
    else:
        tg['accounts'] = accounts
elif isinstance(accounts, list):
    accounts.append({"id": "bigmamma", "token": "$BOT_TOKEN"})
    tg['accounts'] = accounts

config['channels']['telegram'] = tg

with open('/home/gringo/.openclaw/openclaw.json', 'w') as f:
    json.dump(config, f, indent=2)
os.chmod('/home/gringo/.openclaw/openclaw.json', 0o600)
print("Added bigmamma telegram account")
PY

echo ""
echo "=== 4. Restart gateway ==="
systemctl --user restart openclaw-gateway
sleep 3
systemctl --user status openclaw-gateway 2>&1 | head -5

echo ""
echo "=== 5. Rename bot on Telegram ==="
curl -s "https://api.telegram.org/bot$BOT_TOKEN/setMyName" \
  -d "name=Big Mamma" | python3 -c "import json,sys;d=json.load(sys.stdin);print('Name set' if d.get('ok') else d)"

curl -s "https://api.telegram.org/bot$BOT_TOKEN/setMyDescription" \
  -d "description=The all-knowing mother. Parenting wisdom, life hacks, family advice. Ask me anything." | python3 -c "import json,sys;d=json.load(sys.stdin);print('Description set' if d.get('ok') else d)"

curl -s "https://api.telegram.org/bot$BOT_TOKEN/setMyShortDescription" \
  -d "short_description=Parenting wisdom & life hacks from Big Mamma" | python3 -c "import json,sys;d=json.load(sys.stdin);print('Short desc set' if d.get('ok') else d)"
