#!/bin/bash

echo "╔══════════════════════════════════════════════╗"
echo "║  BOT-WAVE FULL REBRAND AUDIT                ║"
echo "╚══════════════════════════════════════════════╝"

echo ""
echo "=== 1. OLD BRAND NAMES IN SITE FILES ==="
cd /home/gringo/lyfers-site
for term in "Bot-Wave" "SGK1904" "SoloForge" "soloforge" "SOLOFORGE" "Lyfer" "lyfer" "LYFER" "plumber" "muerte"; do
    count=$(grep -rl "$term" . --include="*.html" --include="*.md" --include="*.json" --include="*.xml" --exclude-dir=.git 2>/dev/null | wc -l)
    if [ "$count" -gt 0 ]; then
        echo "  '$term' found in $count files:"
        grep -rl "$term" . --include="*.html" --include="*.md" --include="*.json" --include="*.xml" --exclude-dir=.git 2>/dev/null | sed 's/^/    /'
    fi
done

echo ""
echo "=== 2. OLD BRAND NAMES IN OPENCLAW ==="
cd /home/gringo/.openclaw
for term in "Bot-Wave" "SoloForge" "soloforge" "Lyfer" "lyfer" "plumber"; do
    count=$(grep -rl "$term" workspace/ scripts/ cron/ --include="*.md" --include="*.json" --include="*.py" --include="*.sh" 2>/dev/null | wc -l)
    if [ "$count" -gt 0 ]; then
        echo "  '$term' found in $count files:"
        grep -rl "$term" workspace/ scripts/ cron/ --include="*.md" --include="*.json" --include="*.py" --include="*.sh" 2>/dev/null | sed 's/^/    /'
    fi
done

echo ""
echo "=== 3. TELEGRAM BOT NAMES ==="
source /home/gringo/.openclaw/.env
for var in TELEGRAM_BOT_TOKEN TELEGRAM_BUSINESS_BOT_TOKEN TELEGRAM_CAPTAIN_BOT_TOKEN TELEGRAM_BIGMAMMA_BOT_TOKEN TELEGRAM_BANKSY_BOT_TOKEN TELEGRAM_JOBSITE_BOT_TOKEN TELEGRAM_DICKTRACY_BOT_TOKEN; do
    token="${!var}"
    if [ -n "$token" ]; then
        result=$(curl -s "https://api.telegram.org/bot${token}/getMe" 2>/dev/null)
        name=$(echo "$result" | python3 -c "import json,sys;d=json.load(sys.stdin);print(f'{d[\"result\"][\"first_name\"]} (@{d[\"result\"][\"username\"]})')" 2>/dev/null)
        echo "  $var -> $name"
    fi
done

echo ""
echo "=== 4. SITEMAP & ROBOTS ==="
cat /home/gringo/lyfers-site/sitemap.xml 2>/dev/null | grep -i "zombie760\|sgk\|soloforge\|loc" | head -10
echo "---"
cat /home/gringo/lyfers-site/robots.txt 2>/dev/null

echo ""
echo "=== 5. STRIPE LINKS ==="
grep -roh "https://buy.stripe.com/[^ \"'<]*" /home/gringo/lyfers-site/*.html 2>/dev/null | sort -u

echo ""
echo "=== 6. INCONSISTENT 'BotWave' vs 'Bot-Wave' ==="
cd /home/gringo/lyfers-site
grep -rn "BotWave\b" . --include="*.html" --include="*.md" --exclude-dir=.git 2>/dev/null | grep -v "Bot-Wave" | head -10

echo ""
echo "=== 7. OLD IMAGERY REFERENCES ==="
grep -rn "muerte\|matrix\|sgk-logo\|chicano" . --include="*.html" --exclude-dir=.git 2>/dev/null | head -10

echo ""
echo "=== AUDIT COMPLETE ==="
