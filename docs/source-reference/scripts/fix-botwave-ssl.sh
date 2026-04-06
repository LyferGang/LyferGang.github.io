#!/bin/bash
set -e

# Extract GitHub token from git remote
GH_TOKEN=$(cd /home/gringo/lyfers-site && git remote get-url origin | grep -oP 'ghp_[^@]+')
REPO="Zombie760/Zombie760.github.io"
CF_TOKEN="NuNqZ4GSQKU7kM9LtB_Gi6ikKFsXx2opkaN45rHW"
CF_ZONE="3206bb928b4860e501dbeaeb6f96f3d6"

echo "=== 1. Configure GitHub Pages custom domain ==="
curl -s -X PUT "https://api.github.com/repos/$REPO/pages" \
  -H "Authorization: token $GH_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  -d '{"cname":"botwave.app","source":{"branch":"main","path":"/"}}' | python3 -c "
import json,sys
d=json.load(sys.stdin)
print(f'CNAME: {d.get(\"cname\",\"?\")}')
print(f'HTTPS enforced: {d.get(\"https_enforced\",\"?\")}')
print(f'Status: {d.get(\"status\",\"?\")}')
" 2>/dev/null || echo "GitHub API call done"

echo ""
echo "=== 2. Check GitHub Pages HTTPS cert status ==="
curl -s "https://api.github.com/repos/$REPO/pages" \
  -H "Authorization: token $GH_TOKEN" \
  -H "Accept: application/vnd.github+json" | python3 -c "
import json,sys
d=json.load(sys.stdin)
print(f'CNAME: {d.get(\"cname\",\"N/A\")}')
print(f'HTTPS enforced: {d.get(\"https_enforced\",\"N/A\")}')
print(f'Status: {d.get(\"status\",\"N/A\")}')
print(f'URL: {d.get(\"html_url\",\"N/A\")}')
" 2>/dev/null

echo ""
echo "=== 3. Test direct GitHub Pages response ==="
curl -sI "https://zombie760.github.io" 2>&1 | head -5

echo ""
echo "=== 4. Test botwave.app through Cloudflare ==="
curl -sI "https://botwave.app" 2>&1 | grep -E "^(HTTP|server|cf-|strict|location)" | head -5

echo ""
echo "=== 5. Test HTTP (non-SSL) to check Cloudflare Flexible mode ==="
curl -sI "http://botwave.app" 2>&1 | grep -E "^(HTTP|server|location)" | head -5

echo ""
echo "=== 6. Check Downloads/cloudflare folder ==="
ls /home/gringo/Downloads/ 2>/dev/null | grep -i cloud || echo "No cloudflare folder found"

