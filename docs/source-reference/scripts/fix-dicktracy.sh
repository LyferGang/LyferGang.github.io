#!/bin/bash
set -e

echo "=== FIX DICK TRACY ==="

echo "--- 1. Test with thinking disabled ---"
# Qwen3 supports /no_think to disable reasoning mode
curl -s http://localhost:1234/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model":"qwen3-8b-192k-context-6x-josiefied-uncensored",
    "messages":[
      {"role":"system","content":"You are Dick Tracy, a red team specialist. Respond directly without thinking tags. Be concise."},
      {"role":"user","content":"Hello, test message. Respond in one sentence."}
    ],
    "max_tokens":100,
    "temperature":0.7
  }' 2>/dev/null | python3 -c "
import json,sys,re
d=json.load(sys.stdin)
if 'choices' in d:
    content = d['choices'][0]['message']['content']
    # Strip think tags if present
    clean = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL).strip()
    print(f'Raw length: {len(content)}')
    print(f'Clean length: {len(clean)}')
    print(f'Response: {clean[:300]}')
    if '<think>' in content:
        print('WARNING: Model still using <think> tags')
" 2>/dev/null

echo ""
echo "--- 2. Check Dick Tracy token ---"
source /home/gringo/.openclaw/.env
curl -s "https://api.telegram.org/bot${TELEGRAM_DICKTRACY_BOT_TOKEN}/getMe" | python3 -c "
import json,sys
d=json.load(sys.stdin)
if d.get('ok'):
    print(f'Bot: {d[\"result\"][\"first_name\"]} (@{d[\"result\"][\"username\"]})')
    print(f'Token is VALID')
else:
    print(f'Token ERROR: {d}')
"

echo ""
echo "--- 3. Check gateway logs for DT responses ---"
journalctl --user -u openclaw-gateway --since "10 min ago" --no-pager 2>/dev/null | grep -i "dicktracy\|871142\|qwen\|vllm\|think\|timeout\|agent.*reply\|agent.*response" | tail -20

echo ""
echo "--- 4. Check model provider config ---"
python3 << 'PY'
import json
with open("/home/gringo/.openclaw/openclaw.json") as f:
    config = json.load(f)

providers = config.get("models",{}).get("providers",{})
for name, p in providers.items():
    if "vllm" in name.lower() or "local" in name.lower() or "1234" in str(p):
        print(f"Provider: {name}")
        print(f"  Config: {json.dumps(p, indent=2)[:500]}")
PY
