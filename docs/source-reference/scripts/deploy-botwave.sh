#!/bin/bash
set -e
cd /home/gringo/lyfers-site

echo "=== 1. Back up current index.html ==="
cp index.html index-old-backup.html

echo "=== 2. Deploy new professional site ==="
cp index-new-pro.html index.html

echo "=== 3. Stage and commit ==="
git add index.html index-old-backup.html index-new-pro.html CNAME
git status --short

echo "=== 4. Committing ==="
git commit -m "$(cat <<'EOF'
Deploy BotWave professional rebrand

- Complete site redesign with clean SaaS aesthetic
- New brand: BotWave (matching botwave.app domain)
- Professional typography (Plus Jakarta Sans + DM Sans)
- Live Telegram chat mockup demo in hero section
- Clean agent gallery, pricing cards, FAQ section
- Trust bar with platform deployment logos
- Scroll reveal animations
- Mobile responsive
- JSON-LD structured data for SEO

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
EOF
)"

echo "=== 5. Pushing to GitHub Pages ==="
git push origin main

echo "=== DONE ==="
echo "Site live at: https://botwave.app"
