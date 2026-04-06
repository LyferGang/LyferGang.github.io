#!/bin/bash
set -e

CONFIG="/home/gringo/.openclaw/openclaw.json"

echo "=== Converting PaperChase → Big Mamma ==="

python3 << 'PY'
import json

with open('/home/gringo/.openclaw/openclaw.json', 'r') as f:
    config = json.load(f)

agents = config['agents']['list']

for a in agents:
    if a.get('id') == 'paperchase':
        a['id'] = 'bigmamma'
        a['model'] = 'openrouter/meta-llama/llama-3.3-70b-instruct:free'
        a['workspace'] = '/home/gringo/.openclaw/workspace/bigmamma'
        print(f"Converted paperchase → bigmamma")
        print(f"  Model: {a['model']}")
        print(f"  Workspace: {a['workspace']}")
        break

# Remove duplicate bigmamma if one was added earlier
seen = set()
deduped = []
for a in agents:
    aid = a.get('id')
    if aid == 'bigmamma' and aid in seen:
        print(f"Removed duplicate bigmamma entry")
        continue
    seen.add(aid)
    deduped.append(a)

config['agents']['list'] = deduped

with open('/home/gringo/.openclaw/openclaw.json', 'w') as f:
    json.dump(config, f, indent=2)

import os
os.chmod('/home/gringo/.openclaw/openclaw.json', 0o600)
print(f"\nTotal agents: {len(deduped)}")
PY

echo ""
echo "=== Updating workspace ==="
# PaperChase workspace becomes Big Mamma's
if [ -d /home/gringo/.openclaw/workspace/paperchase ]; then
    echo "Backing up old PaperChase SOUL.md"
    cp /home/gringo/.openclaw/workspace/paperchase/SOUL.md /home/gringo/.openclaw/workspace/paperchase/SOUL.md.bak 2>/dev/null || true
fi

echo ""
echo "=== Big Mamma SOUL.md already at /home/gringo/.openclaw/workspace/bigmamma/SOUL.md ==="
ls -la /home/gringo/.openclaw/workspace/bigmamma/SOUL.md

echo ""
echo "=== Done. Big Mamma now uses @paperchaseSGK_bot ==="
echo "Restart the gateway to pick up changes:"
echo "  systemctl --user restart openclaw-gateway"
