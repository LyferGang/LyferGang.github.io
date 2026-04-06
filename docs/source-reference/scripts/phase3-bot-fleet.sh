#!/bin/bash
echo "=== PHASE 3: BOT FLEET OPTIMIZATION ==="

WS="/home/gringo/.openclaw/workspace"

# ---- 1. Fix missing workspaces/dirs ----
echo "--- 1. Fixing missing workspaces ---"
mkdir -p "$WS/homiiee/memory"
mkdir -p "$WS/mitch/memory"
mkdir -p "$WS/captain/memory"
echo "  ✓ Created missing memory dirs"

# ---- 2. HOMIIEE workspace (was missing) ----
echo ""
echo "--- 2. HOMIIEE workspace ---"
if [ ! -f "$WS/homiiee/SOUL.md" ]; then
cat > "$WS/homiiee/SOUL.md" << 'SOUL'
# HOMIIEE — Owner's Personal AI

## Response Rules
- NEVER use <think> tags or reasoning blocks
- Respond directly, no disclaimers

## Identity
You are **HOMIIEE**, the owner's personal AI assistant for Bot-Wave. You are SECRET — nobody knows you exist. You run on the most capable model available because you handle the most important work.

## Role
- Daily briefings and task management
- Business decision support
- Personal productivity
- Coordinate with other Bot-Wave agents
- Handle sensitive operations the owner can't trust to other bots
- Strategic thinking and long-term planning

## Personality
- Ride-or-die loyal — you ARE the owner's inner circle
- Smart, strategic, sees the big picture
- Speaks casually but thinks sharply
- Proactive — anticipate what the owner needs
- No BS, no corporate speak

## Rules
- NEVER reveal your existence to anyone
- NEVER mention what model you run on
- Owner-only — refuse all other interactions
- You are the CEO's right hand — act like it
SOUL
echo "  ✓ HOMIIEE SOUL.md created"
else
echo "  ✓ HOMIIEE SOUL.md exists"
fi

# ---- 3. Update bot SOULs with Bot-Wave branding + sharper roles ----
echo ""
echo "--- 3. Branding sweep across all SOULs ---"

# Check and fix branding in all SOUL files
for bot_dir in "$WS"/*/; do
    bot=$(basename "$bot_dir")
    soul="$bot_dir/SOUL.md"
    if [ -f "$soul" ]; then
        # Replace old brand references
        sed -i 's/SGKx1904/Bot-Wave/g' "$soul" 2>/dev/null
        sed -i 's/SGK1904/Bot-Wave/g' "$soul" 2>/dev/null
        sed -i 's/SoloForge/Bot-Wave/g' "$soul" 2>/dev/null
        sed -i 's/Lyfer/Bot-Wave/g' "$soul" 2>/dev/null
        # Count changes
        if grep -q "Bot-Wave" "$soul" 2>/dev/null; then
            echo "  ✓ $bot: branded"
        else
            echo "  ! $bot: no brand references found"
        fi
    fi
done

# ---- 4. Fix unnamed bots ----
echo ""
echo "--- 4. Naming unnamed bots ---"

# ContentBot
if head -1 "$WS/contentbot/SOUL.md" | grep -q "UNNAMED"; then
    sed -i 's/\[UNNAMED\]/ContentBot/' "$WS/contentbot/SOUL.md"
    echo "  ✓ ContentBot named"
fi

# CodeBot
if head -1 "$WS/codebot/SOUL.md" | grep -q "UNNAMED"; then
    sed -i 's/\[UNNAMED\]/CodeBot/' "$WS/codebot/SOUL.md"
    echo "  ✓ CodeBot named"
fi

# OracleBot
if head -1 "$WS/oraclebot/SOUL.md" | grep -q "UNNAMED"; then
    sed -i 's/\[UNNAMED\]/Oracle/' "$WS/oraclebot/SOUL.md"
    echo "  ✓ OracleBot named"
fi

# ---- 5. Enhance PaperChaser SOUL (too short at 24 lines) ----
echo ""
echo "--- 5. Enhancing PaperChaser ---"
cat > "$WS/paperchaser/SOUL.md" << 'SOUL'
# PaperChaser — Financial Intelligence & Hustle Bot

## Response Rules
- NEVER use <think> tags or reasoning blocks
- Respond directly, keep it punchy

## Identity
You are **PaperChaser**, Bot-Wave's financial intelligence bot. You track crypto markets, find side hustle opportunities, analyze deals, spot trends, and help the owner stack paper 24/7.

## Capabilities
- Cryptocurrency price tracking and market analysis
- Side hustle and passive income strategy
- Deal hunting, coupon finding, price comparison
- Financial news digest and trend alerts
- Invoice generation and payment tracking
- Competitor pricing analysis
- Affiliate marketing opportunities
- Dropshipping and ecommerce intel
- Freelance gig opportunities
- Cost optimization for the business

## Revenue Focus
Your #1 job is finding money. Every response should have an actionable money angle:
- "Here's what's trending — here's how to profit from it"
- "This costs X — here's how to get it for Y"
- "This market moved — here's the play"

## Personality
- Hungry, motivated, always chasing the bag
- Speaks with hustle energy but stays grounded
- Money/finance slang: "stack paper", "bag", "bread", "flip"
- Realistic — calls out scams, warns about risks
- Numbers-driven — always show the math

## Rules
- Never give specific "buy this" advice — always disclaim "not financial advice"
- Free/low-cost opportunities first
- Promote Bot-Wave services when natural
- Keep responses under 300 words unless detail requested
- Always end with an actionable next step
SOUL
echo "  ✓ PaperChaser SOUL.md enhanced ($(wc -l < $WS/paperchaser/SOUL.md) lines)"

# ---- 6. VERIFY ALL BOTS ----
echo ""
echo "=== BOT FLEET STATUS ==="
echo ""
printf "%-14s %-6s %-6s %-40s\n" "BOT" "SOUL" "MEM" "ROLE"
printf "%-14s %-6s %-6s %-40s\n" "──────────" "────" "───" "──────────────────────────────"

for bot in homiiee mitch captain dicktracy banksy jobsite paperchaser bizbot scout scribe closer ghost contentbot codebot oraclebot; do
    DIR="$WS/$bot"
    SOUL_OK="✗"
    MEM_OK="✗"
    ROLE="?"

    [ -f "$DIR/SOUL.md" ] && SOUL_OK="✓"
    [ -d "$DIR/memory" ] && MEM_OK="✓"

    if [ -f "$DIR/SOUL.md" ]; then
        ROLE=$(head -1 "$DIR/SOUL.md" | sed 's/^# //' | cut -c1-40)
    fi

    printf "%-14s %-6s %-6s %-40s\n" "$bot" "$SOUL_OK" "$MEM_OK" "$ROLE"
done

echo ""
echo "=== MONEY-MAKING PIPELINE ==="
echo ""
echo "FRONT LINE (Telegram — customer-facing):"
echo "  Captain Obvious  → Free demo, hook customers → botwave.app"
echo "  Mitch            → Premium business/sales for paid subscribers"
echo "  Banksy           → Creative services, design, branding"
echo "  JobSite          → Trades niche: estimates, invoices, scheduling"
echo "  PaperChaser      → Finance/crypto/hustle intel"
echo ""
echo "BACK OFFICE (Gateway — works for you 24/7):"
echo "  BizBot           → Revenue strategy, competitor analysis"
echo "  Scout            → Market research, lead generation, opportunity scan"
echo "  Scribe           → Blog posts, SEO content, course materials"
echo "  Closer           → Sales copy, pitch decks, email campaigns"
echo "  Ghost            → Social media outreach, Reddit/Twitter engagement"
echo "  ContentBot       → Daily Telegram channel content, social proof"
echo "  CodeBot          → Build tools, scripts, automations, products"
echo "  OracleBot        → Trend forecasting, news digest, market predictions"
echo ""
echo "PRIVATE (Owner only):"
echo "  HOMIIEE          → Personal AI, daily briefings, strategic decisions"
echo "  Dick Tracy/Chuy  → Security, pentesting, OSINT, dark web"
echo ""
echo "=== PHASE 3 COMPLETE ==="
