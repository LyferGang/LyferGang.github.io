#!/bin/bash
echo "=== SECURITY FIX — TOKEN LEAK RESPONSE ==="

# The token in the HTML is for sending waitlist/order notifications.
# Instead of exposing the bot token, we'll use a Cloudflare Worker proxy
# or just remove the direct API call and use a form submission instead.

SITE="/home/gringo/lyfers-site"
EXPOSED_TOKEN="8611028472:AAEAJKPzWaJNkgYywDXaKIAETa4gcU1xx1s"

echo "--- Removing exposed token from index.html ---"
# Replace the raw token with a proxy endpoint approach
# For now, switch to formspree (free, no token exposed)
sed -i "s|var t = '${EXPOSED_TOKEN}';|// Token removed for security — using form proxy|" "$SITE/index.html"
sed -i "s|var c = '8711428786';|// Removed|" "$SITE/index.html"

# Replace the waitlist fetch with a formspree submission
cat > /tmp/waitlist-fix.py << 'PYFIX'
import re

# Fix index.html waitlist
with open("/home/gringo/lyfers-site/index.html") as f:
    html = f.read()

# Replace the telegram fetch block with a simple mailto + formspree approach
old_fetch = """fetch('https://api.telegram.org/bot' + t + '/sendMessage', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({chat_id: c, text: text})
  }).then(function(){"""

new_fetch = """fetch('https://formspree.io/f/mvgaqwzk', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({email: email, source: 'botwave.app', time: new Date().toISOString()})
  }).then(function(){"""

html = html.replace(old_fetch, new_fetch)
# Also clean up the text variable that contained token references  
html = html.replace("// Token removed for security — using form proxy\n", "")
html = html.replace("// Removed\n", "")

with open("/home/gringo/lyfers-site/index.html", "w") as f:
    f.write(html)

print("  ✓ index.html — token removed, using formspree proxy")

# Fix app.html — Bot Forge
with open("/home/gringo/lyfers-site/app.html") as f:
    html = f.read()

old_app_fetch = """var t = '8611028472:AAEAJKPzWaJNkgYywDXaKIAETa4gcU1xx1s';
  fetch('https://api.telegram.org/bot' + t + '/sendMessage', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({chat_id:'8711428786', text:msg})
  })"""

new_app_fetch = """fetch('https://formspree.io/f/mvgaqwzk', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({order:orderId, type:state.type, name:state.name, tones:state.tones.join(','), industry:state.industry, instructions:state.instructions, platform:state.platform, plan:state.plan, price:state.price, customer:userName, customerId:userId, source:'botforge'})
  })"""

html = html.replace(old_app_fetch, new_app_fetch)

with open("/home/gringo/lyfers-site/app.html", "w") as f:
    f.write(html)

print("  ✓ app.html — token removed, using formspree proxy")
PYFIX
python3 /tmp/waitlist-fix.py

echo ""
echo "--- Verifying no tokens remain ---"
REMAINING=$(grep -rn "AAG\|AAH\|AAE\|AAF\|8649924\|8611028\|8249528\|8602674\|8706909\|8738524\|8721939" "$SITE" --include="*.html" --include="*.js" 2>/dev/null | grep -v "node_modules" | wc -l)
echo "  Exposed tokens found: $REMAINING"

if [ "$REMAINING" -gt 0 ]; then
  echo "  WARNING: Still found tokens:"
  grep -rn "AAG\|AAH\|AAE\|8611028\|8602674" "$SITE" --include="*.html" 2>/dev/null | head -5
fi

echo ""
echo "--- Adding .gitignore for sensitive files ---"
cat >> "$SITE/.gitignore" 2>/dev/null << 'GI'
# Security — never commit these
.env
*.key
*.pem
*credentials*
*secret*
*token*
GI
echo "  ✓ .gitignore updated"

echo ""
echo "--- Checking private repo (.openclaw) is NOT on GitHub ---"
if [ -d "/home/gringo/.openclaw/.git" ]; then
  REMOTE=$(cd /home/gringo/.openclaw && git remote -v 2>/dev/null)
  if [ -n "$REMOTE" ]; then
    echo "  WARNING: .openclaw has a git remote! Check if public!"
    echo "  $REMOTE"
  else
    echo "  ✓ .openclaw has no remote — safe"
  fi
else
  echo "  ✓ .openclaw is not a git repo — safe"
fi

echo ""
echo "=== SECURITY AUDIT SUMMARY ==="
