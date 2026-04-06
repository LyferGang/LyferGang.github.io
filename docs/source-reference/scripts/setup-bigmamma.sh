#!/bin/bash
set -e

# Check OpenRouter models available
echo "=== Checking OpenRouter free models with large context ==="
source /home/gringo/.openclaw/.env

# Check existing bot configs for template
echo ""
echo "=== Existing bot structure ==="
ls /home/gringo/.openclaw/workspace/*/SOUL.md 2>/dev/null
echo "---"
cat /home/gringo/.openclaw/openclaw.json 2>/dev/null | python3 -c "
import json,sys
d=json.load(sys.stdin)
# Show bot config structure
bots = d.get('bots', d.get('agents', {}))
if isinstance(bots, list):
    for b in bots:
        print(f'Bot: {b.get(\"name\",\"?\")} - {b.get(\"platform\",\"?\")} - {b.get(\"provider\",\"?\")}')
elif isinstance(bots, dict):
    for k,v in bots.items():
        print(f'Bot: {k} - {v}')
else:
    # Show top-level keys
    for k in d.keys():
        print(f'Key: {k}')
" 2>/dev/null || echo "Could not parse config"

echo ""
echo "=== Check if Big Mamma workspace exists ==="
ls /home/gringo/.openclaw/workspace/bigmamma/ 2>/dev/null || echo "Not yet created"
