#!/bin/bash

echo "=== DICK TRACY DEBUG ==="

echo ""
echo "--- 1. Gateway status ---"
systemctl --user status openclaw-gateway 2>&1 | head -5

echo ""
echo "--- 2. Dick Tracy config ---"
python3 << 'PY'
import json
with open("/home/gringo/.openclaw/openclaw.json") as f:
    config = json.load(f)

# Agent config
for a in config["agents"]["list"]:
    if a.get("id") == "dicktracy":
        print(f"Agent ID: {a['id']}")
        print(f"Model: {a.get('model','?')}")
        print(f"Workspace: {a.get('workspace','?')}")
        print(f"Tools allow: {a.get('tools',{}).get('allow','?')}")
        break

# Binding
for b in config["bindings"]:
    if b.get("agentId") == "dicktracy":
        print(f"\nBinding: {json.dumps(b)}")
        break

# Channel account
acct = config["channels"]["telegram"]["accounts"].get("dicktracy",{})
print(f"\nTelegram account:")
print(f"  enabled: {acct.get('enabled')}")
print(f"  dmPolicy: {acct.get('dmPolicy')}")
print(f"  allowFrom: {acct.get('allowFrom')}")
if acct.get('customModel'):
    print(f"  customModel: {acct.get('customModel')}")
PY

echo ""
echo "--- 3. LM Studio connectivity ---"
curl -s http://localhost:1234/v1/models 2>/dev/null | python3 -c "
import json,sys
d=json.load(sys.stdin)
for m in d.get('data',[]):
    print(f'  Model: {m[\"id\"]}')
" 2>/dev/null || echo "  LM Studio not responding on :1234"

echo ""
echo "--- 4. Test LM Studio directly ---"
curl -s http://localhost:1234/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen3-8b-192k-context-6x-josiefied-uncensored","messages":[{"role":"user","content":"Say hello in one sentence"}],"max_tokens":50}' 2>/dev/null | python3 -c "
import json,sys
d=json.load(sys.stdin)
if 'choices' in d:
    print(f'  Response: {d[\"choices\"][0][\"message\"][\"content\"][:200]}')
elif 'error' in d:
    print(f'  Error: {d[\"error\"]}')
else:
    print(f'  Raw: {json.dumps(d)[:300]}')
" 2>/dev/null || echo "  LM Studio request failed"

echo ""
echo "--- 5. Gateway logs for dicktracy ---"
journalctl --user -u openclaw-gateway --since "5 min ago" --no-pager 2>/dev/null | grep -i "dicktracy\|dick\|tracy\|vllm\|qwen\|1234\|error\|timeout" | tail -15

echo ""
echo "--- 6. Check DM policy (owner-only) ---"
echo "Dick Tracy is allowlist-only. Your Telegram user ID must be in the allowFrom list."
echo "Your ID from config: $(python3 -c "
import json
with open('/home/gringo/.openclaw/openclaw.json') as f:
    c=json.load(f)
print(c['channels']['telegram']['accounts'].get('dicktracy',{}).get('allowFrom',['?']))" 2>/dev/null)"
