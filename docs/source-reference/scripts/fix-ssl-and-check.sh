#!/bin/bash
GH_TOKEN=$(cd /home/gringo/lyfers-site && git remote get-url origin | grep -oP 'ghp_[^@]+')
REPO="Zombie760/Zombie760.github.io"

echo "=== Requesting GitHub Pages HTTPS enforcement ==="
# First request a pages build to trigger cert provisioning
curl -s -X POST "https://api.github.com/repos/$REPO/pages/builds" \
  -H "Authorization: token $GH_TOKEN" \
  -H "Accept: application/vnd.github+json" | python3 -c "
import json,sys
d=json.load(sys.stdin)
print(f'Build status: {d.get(\"status\",d)}')
" 2>/dev/null

echo ""
echo "=== Enable HTTPS enforcement ==="
curl -s -X PUT "https://api.github.com/repos/$REPO/pages" \
  -H "Authorization: token $GH_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  -d '{"cname":"botwave.app","https_enforced":true,"source":{"branch":"main","path":"/"}}' | python3 -c "
import json,sys
d=json.load(sys.stdin)
if 'message' in d:
    print(f'Error: {d[\"message\"]}')
else:
    print(f'HTTPS enforced: {d.get(\"https_enforced\")}')
    print(f'Status: {d.get(\"status\")}')
" 2>/dev/null

echo ""
echo "=== Check Downloads/cloudflare contents ==="
ls -la /home/gringo/Downloads/cloudflare/ 2>/dev/null | head -20
echo "---"
file /home/gringo/Downloads/cloudflare.4.14.2.zip 2>/dev/null
