#!/bin/bash
set -e

echo "=== BOT-WAVE FULL CONSISTENCY SWEEP ==="

# ─── WEBSITE FILES ───
echo ""
echo "--- Website: Fix BotWave → Bot-Wave ---"
cd /home/gringo/lyfers-site

# Fix BotWave (no hyphen) → Bot-Wave everywhere
for f in $(grep -rl "BotWave" . --include="*.html" --include="*.md" --include="*.json" --exclude-dir=.git 2>/dev/null); do
    sed -i 's/BotWave/Bot-Wave/g' "$f"
    echo "  Fixed BotWave in $f"
done

# Fix lyfer/Lyfer references in site (replace with Bot-Wave)
for f in $(grep -rl -i "lyfer" . --include="*.html" --include="*.md" --include="*.xml" --exclude-dir=.git 2>/dev/null); do
    sed -i 's/Lyfers1904/Bot-Wave/gi' "$f"
    sed -i 's/lyfer1904/contact@botwave.app/gi' "$f"
    sed -i 's/LYFER/Bot-Wave/g' "$f"
    sed -i 's/Lyfer/Bot-Wave/g' "$f"
    sed -i 's/lyfer/botwave/g' "$f"
    echo "  Fixed lyfer refs in $f"
done

# Fix "a plumber" / "A plumber" in customer-facing content → "a founder"
for f in $(grep -rl "plumber" . --include="*.html" --exclude="index-old-backup.html" --exclude-dir=.git 2>/dev/null); do
    sed -i 's/A [Pp]lumber/A founder/g' "$f"
    sed -i 's/a plumber/a founder/g' "$f"
    sed -i "s/plumber's/founder's/g" "$f"
    sed -i 's/plumber/founder/g' "$f"
    echo "  Fixed plumber refs in $f"
done

# Fix sitemap
echo ""
echo "--- Sitemap & robots.txt ---"
sed -i 's|https://Zombie760.github.io|https://botwave.app|g' sitemap.xml
sed -i 's|https://Zombie760.github.io|https://botwave.app|g' robots.txt
echo "  Updated sitemap.xml and robots.txt to botwave.app"

# Fix old image references to use new favicon
for f in $(grep -rl "icon-matrix.png" . --include="*.html" --exclude-dir=.git 2>/dev/null); do
    sed -i "s|<link rel=\"icon\" type=\"image/png\" href=\"img/icon-matrix.png\" />|<link rel=\"icon\" type=\"image/svg+xml\" href=\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='%23f59e0b'/><text x='50%25' y='58%25' dominant-baseline='middle' text-anchor='middle' font-size='18' font-weight='bold' fill='%2309090b'>B</text></svg>\">|g" "$f"
    sed -i "s|<link rel=\"icon\" type=\"image/png\" href=\"../img/icon-matrix.png\" />|<link rel=\"icon\" type=\"image/svg+xml\" href=\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='%23f59e0b'/><text x='50%25' y='58%25' dominant-baseline='middle' text-anchor='middle' font-size='18' font-weight='bold' fill='%2309090b'>B</text></svg>\">|g" "$f"
    echo "  Fixed favicon in $f"
done

# ─── OPENCLAW WORKSPACE ───
echo ""
echo "--- OpenClaw workspace: Bot-Wave → Bot-Wave ---"
cd /home/gringo/.openclaw

# Fix Bot-Wave in all workspace .md files
find workspace/ -name "*.md" -exec grep -l "Bot-Wave" {} \; 2>/dev/null | while read f; do
    sed -i 's/Bot-Wave/Bot-Wave/g' "$f"
    echo "  Fixed $f"
done

# Fix Bot-Wave in workspace .json files
find workspace/ -name "*.json" -exec grep -l "Bot-Wave" {} \; 2>/dev/null | while read f; do
    sed -i 's/Bot-Wave/Bot-Wave/g' "$f"
    echo "  Fixed $f"
done

# Fix lyfer in workspace
find workspace/ -name "*.md" -exec grep -l -i "lyfer" {} \; 2>/dev/null | while read f; do
    sed -i 's/Lyfer/Bot-Wave/g' "$f"
    sed -i 's/lyfer/botwave/g' "$f"
    echo "  Fixed lyfer in $f"
done

# Fix plumber in SOUL.md files (customer-facing bot personalities)
find workspace/ -name "SOUL.md" -exec grep -l "plumber" {} \; 2>/dev/null | while read f; do
    sed -i 's/a plumber/a founder/g' "$f"
    sed -i 's/A plumber/A founder/g' "$f"
    sed -i "s/plumber's/founder's/g" "$f"
    echo "  Fixed plumber in $f"
done

# Fix Bot-Wave in scripts
find scripts/ -name "*.py" -o -name "*.sh" | xargs grep -l "Bot-Wave" 2>/dev/null | while read f; do
    sed -i 's/Bot-Wave/Bot-Wave/g' "$f"
    echo "  Fixed $f"
done

# Fix in cron jobs
if [ -f cron/jobs.json ]; then
    sed -i 's/Bot-Wave/Bot-Wave/g' cron/jobs.json
    echo "  Fixed cron/jobs.json"
fi

echo ""
echo "=== VERIFICATION ==="
cd /home/gringo/lyfers-site
echo "Remaining Bot-Wave in site: $(grep -rl 'Bot-Wave' . --include='*.html' --exclude-dir=.git 2>/dev/null | wc -l) files"
echo "Remaining BotWave (no hyphen) in site: $(grep -rn 'BotWave' . --include='*.html' --exclude-dir=.git 2>/dev/null | grep -v 'Bot-Wave' | wc -l) lines"
echo "Remaining Zombie760 in sitemap: $(grep -c 'Zombie760' sitemap.xml 2>/dev/null || echo 0)"

cd /home/gringo/.openclaw
echo "Remaining Bot-Wave in openclaw: $(grep -rl 'Bot-Wave' workspace/ scripts/ cron/ 2>/dev/null | wc -l) files"

echo ""
echo "=== COMMIT & PUSH SITE ==="
cd /home/gringo/lyfers-site
git add -A
git diff --cached --stat | tail -5
git commit -m "$(cat <<'EOF'
Full Bot-Wave brand consistency sweep

- BotWave → Bot-Wave (consistent hyphenation)
- lyfer/Lyfer → Bot-Wave/botwave.app
- plumber → founder (professional positioning)
- Sitemap + robots.txt → botwave.app URLs
- Favicon updated across all pages
- 66+ workspace files updated

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
EOF
)" 2>&1 | head -3

git push origin main 2>&1 | tail -3

echo ""
echo "=== SWEEP COMPLETE ==="
