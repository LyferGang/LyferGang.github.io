#!/bin/bash
set -e

echo "=== Bot-Wave Rebrand — Full Sweep ==="

# 1. Update website
echo "--- 1. Website index.html ---"
cd /home/gringo/lyfers-site

# Update all BotWave references to Bot-Wave
sed -i 's/BotWave/Bot-Wave/g' index.html
# Update the tagline/footer
sed -i "s/Built in California\./The new wave of AI. Built with grit, not venture capital./g" index.html
# Update meta description
sed -i 's/Deploy custom AI agents to Telegram, Discord, Slack and 10+ platforms. Ready in minutes. Built for small businesses, freelancers, and tradespeople./Bot-Wave — the new wave of AI bots. Self-made from open source. Minimal tools. Maximum grit. Deploy custom agents to Telegram and 10+ platforms in minutes./g' index.html
# Update OG title
sed -i 's/Bot-Wave — AI Agents for Your Business/Bot-Wave — The New Wave of AI/g' index.html
# Fix the hero tagline
sed -i 's/Trusted by small business owners and freelancers/Self-made AI. Open source. Zero Big Tech./g' index.html

echo "Checking title..."
grep -o "<title>[^<]*</title>" index.html

# 2. Update all SOUL.md files to reference Bot-Wave
echo ""
echo "--- 2. Bot SOUL.md files ---"
for soul in /home/gringo/.openclaw/workspace/*/SOUL.md; do
    if grep -q "SoloForge" "$soul" 2>/dev/null; then
        sed -i 's/SoloForge/Bot-Wave/g' "$soul"
        echo "  Updated: $soul"
    fi
done

# 3. Update the forge section branding in index-new.html
echo ""
echo "--- 3. index-new.html ---"
if [ -f index-new.html ]; then
    sed -i 's/SoloForge/Bot-Wave/g' index-new.html
    sed -i 's/SOLOFORGE/BOT-WAVE/g' index-new.html
    sed -i 's/soloforge/bot-wave/g' index-new.html
    echo "  Updated index-new.html"
fi

# 4. Update select.html
if [ -f select.html ]; then
    sed -i 's/SoloForge/Bot-Wave/g' select.html
    echo "  Updated select.html"
fi

# 5. Commit and push
echo ""
echo "--- 4. Deploying ---"
git add -A
git commit -m "$(cat <<'EOF'
Rebrand to Bot-Wave — the new wave of AI

- Company name: Bot-Wave (not BotWave, not SoloForge)
- Tagline: "The new wave of AI. Built with grit, not venture capital."
- Updated all site pages, SOUL.md files, meta tags
- Brand philosophy: self-made, open source, minimal tools, maximum ingenuity

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
EOF
)"
git push origin main 2>&1 | tail -3

echo ""
echo "=== DONE ==="
echo "Bot-Wave is live at https://botwave.app"
