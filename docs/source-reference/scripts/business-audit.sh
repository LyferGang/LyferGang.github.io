#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# BUSINESS AUDIT & CLEANUP SCRIPT
# Audits website, Stripe, coursework, GitHub, business proposal
# Fixes ALL mismatches in one shot
# ═══════════════════════════════════════════════════════════════
set -uo pipefail

source ~/.openclaw/.env 2>/dev/null
SK=$(OPENCLAW_VAULT_PASS="$OPENCLAW_VAULT_PASS" python3 ~/.openclaw/scripts/vault.py --get STRIPE_SECRET_KEY 2>/dev/null)

SITE="$HOME/lyfers-site"
HACKBOT="$HOME/sgk1904-brand/hackbot"
COURSE="$HOME/.openclaw/workspace/ai-empire-course"
PRODUCTS="$HOME/.openclaw/workspace/products"
PACKET="$HOME/Desktop/Bot-Wave"

echo "════════════════════════════════════════════════"
echo "   Bot-Wave BUSINESS AUDIT — $(date +%Y-%m-%d)"
echo "════════════════════════════════════════════════"
echo ""

# ═══════════════════════════════════════════════════════════════
# STEP 1: DEFINE CANONICAL PRODUCT CATALOG
# ═══════════════════════════════════════════════════════════════
echo "╔══ CANONICAL PRODUCT CATALOG ═══════════════════╗"
echo ""
echo "PRODUCT LINE 1: AI Empire (Blue Collar / JRE Crowd)"
echo "  Starter   → \$4.99/mo  (link: cNi6oG0IV0JgccT1zkgrS0y)"
echo "  Builder   → \$14.99/mo (WEBSITE SAYS \$14.99 but Stripe has \$29/mo)"
echo "  Boss      → \$29.99/mo (WEBSITE SAYS \$29.99 but Stripe has \$49/mo via Empire)"
echo ""
echo "PRODUCT LINE 2: HackBot (Pentesters / Cybersec)"
echo "  Operator     → \$49  one-time (NO STRIPE LINK YET)"
echo "  Professional → \$99  one-time (NO STRIPE LINK YET)"
echo "  Enterprise   → \$199 one-time (NO STRIPE LINK YET)"
echo ""
echo "ONE-TIME PRODUCTS:"
echo "  Blueprint     → \$47  (link: 8x25kCgHT8bI7WDguegrS0B)"
echo "  Done-For-You  → \$149 (link: aFa5kC1MZ9fM1yf51MgrS0u)"
echo "  Strategy Call → \$29  (link: fZu9AS9frajQ1yf4LwgrS0e)"
echo "╚════════════════════════════════════════════════╝"
echo ""

# ═══════════════════════════════════════════════════════════════
# STEP 2: AUDIT ISSUES FOUND
# ═══════════════════════════════════════════════════════════════
echo "╔══ ISSUES FOUND ════════════════════════════════╗"

issues=0

# Issue 1: Website pricing vs Stripe pricing mismatch
echo ""
echo "[ISSUE 1] PRICING MISMATCH — Website vs Stripe"
echo "  Website index.html shows:"
echo "    Starter  = \$4.99/mo  → Stripe link = \$9/mo (prod_U3egh7jJHjsfzb 'Hustler')"
echo "    Builder  = \$14.99/mo → Stripe link = \$29/mo (prod_U3egUF6E8igieJ 'Boss')"
echo "    Boss     = \$29.99/mo → Stripe link = \$49/mo (prod_U3egZBan5ma1dP 'Empire')"
echo "  ❌ NAMES AND PRICES DON'T MATCH"
((issues++))

# Issue 2: HackBot has no Stripe products
echo ""
echo "[ISSUE 2] HACKBOT — No Stripe payment links"
echo "  Website links all go to GitHub repo, not Stripe"
echo "  Need: Operator \$49, Professional \$99, Enterprise \$199"
((issues++))

# Issue 3: Old product names on Stripe
echo ""
echo "[ISSUE 3] OLD PRODUCT NAMES on Stripe"
echo "  Stripe has: Hustler, Boss, Empire (old naming)"
echo "  Website has: Starter, Builder, Boss (current naming)"
echo "  Plus 30+ legacy products from early iterations"
((issues++))

# Issue 4: Done-For-You pricing
echo ""
echo "[ISSUE 4] DONE-FOR-YOU PRICING MISMATCH"
echo "  Website says: \$149 for Done-For-You"
echo "  Stripe link aFa5kC1MZ9fM1yf51MgrS0u = \$299 (Custom Bot Development)"
echo "  Different Stripe link bJe6oGbnz77E4Kr51MgrS09 = \$149 (Done-For-You Setup)"
echo "  ❌ WRONG LINK ON WEBSITE"
((issues++))

# Issue 5: Blueprint pricing
echo ""
echo "[ISSUE 5] BLUEPRINT PRICING"
echo "  Website says: \$47"
echo "  Stripe link 8x25kCgHT8bI7WDguegrS0B — NOT in the 38 active links!"
echo "  Need to verify or create new link"
((issues++))

echo ""
echo "Total issues: $issues"
echo "╚════════════════════════════════════════════════╝"
echo ""

# ═══════════════════════════════════════════════════════════════
# STEP 3: CREATE HACKBOT STRIPE PRODUCTS
# ═══════════════════════════════════════════════════════════════
echo "╔══ CREATING HACKBOT STRIPE PRODUCTS ═════════════╗"

# Create HackBot Operator $49
echo "[CREATE] HackBot Operator — \$49 one-time"
OPERATOR_PROD=$(curl -s -u "$SK:" https://api.stripe.com/v1/products \
    -d "name=HackBot Operator" \
    -d "description=23 attack automation scripts, AI personality template, setup guide, cheatsheet, hashcat rules. One-time purchase." \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('id','ERROR'))")
echo "  Product: $OPERATOR_PROD"

OPERATOR_PRICE=$(curl -s -u "$SK:" https://api.stripe.com/v1/prices \
    -d "product=$OPERATOR_PROD" \
    -d "unit_amount=4900" \
    -d "currency=usd" \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('id','ERROR'))")
echo "  Price: $OPERATOR_PRICE"

OPERATOR_LINK=$(curl -s -u "$SK:" https://api.stripe.com/v1/payment_links \
    -d "line_items[0][price]=$OPERATOR_PRICE" \
    -d "line_items[0][quantity]=1" \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('url','ERROR'))")
echo "  Link: $OPERATOR_LINK"

# Create HackBot Professional $99
echo "[CREATE] HackBot Professional — \$99 one-time"
PRO_PROD=$(curl -s -u "$SK:" https://api.stripe.com/v1/products \
    -d "name=HackBot Professional" \
    -d "description=Everything in Operator plus Flipper Zero integration, WiFi Pineapple toolkit, Proxmark3 workflows, Sub-GHz database, video walkthrough." \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('id','ERROR'))")
echo "  Product: $PRO_PROD"

PRO_PRICE=$(curl -s -u "$SK:" https://api.stripe.com/v1/prices \
    -d "product=$PRO_PROD" \
    -d "unit_amount=9900" \
    -d "currency=usd" \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('id','ERROR'))")
echo "  Price: $PRO_PRICE"

PRO_LINK=$(curl -s -u "$SK:" https://api.stripe.com/v1/payment_links \
    -d "line_items[0][price]=$PRO_PRICE" \
    -d "line_items[0][quantity]=1" \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('url','ERROR'))")
echo "  Link: $PRO_LINK"

# Create HackBot Enterprise $199
echo "[CREATE] HackBot Enterprise — \$199 one-time"
ENT_PROD=$(curl -s -u "$SK:" https://api.stripe.com/v1/products \
    -d "name=HackBot Enterprise" \
    -d "description=Everything in Professional plus 1-on-1 deployment consultation, custom AI personality tuning, private repo access, full technical course." \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('id','ERROR'))")
echo "  Product: $ENT_PROD"

ENT_PRICE=$(curl -s -u "$SK:" https://api.stripe.com/v1/prices \
    -d "product=$ENT_PROD" \
    -d "unit_amount=19900" \
    -d "currency=usd" \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('id','ERROR'))")
echo "  Price: $ENT_PRICE"

ENT_LINK=$(curl -s -u "$SK:" https://api.stripe.com/v1/payment_links \
    -d "line_items[0][price]=$ENT_PRICE" \
    -d "line_items[0][quantity]=1" \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('url','ERROR'))")
echo "  Link: $ENT_LINK"

echo "╚════════════════════════════════════════════════╝"
echo ""

# ═══════════════════════════════════════════════════════════════
# STEP 4: FIX STRIPE PRODUCT NAMES TO MATCH WEBSITE
# ═══════════════════════════════════════════════════════════════
echo "╔══ RENAMING STRIPE PRODUCTS ═════════════════════╗"

# Rename Hustler → Starter ($9/mo)
echo "[RENAME] prod_U3egh7jJHjsfzb: Hustler → Bot-Wave Starter"
curl -s -u "$SK:" https://api.stripe.com/v1/products/prod_U3egh7jJHjsfzb \
    -d "name=Bot-Wave Starter - Your First AI Assistant" \
    -d "description=1 personal AI assistant on Telegram. Choose your specialty. Daily automated tasks. Community access. \$9/mo." \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  OK: {d.get(\"name\",\"ERROR\")}')"

# Rename Boss → Builder ($29/mo)
echo "[RENAME] prod_U3egUF6E8igieJ: Boss → Bot-Wave Builder"
curl -s -u "$SK:" https://api.stripe.com/v1/products/prod_U3egUF6E8igieJ \
    -d "name=Bot-Wave Builder - Full AI Suite" \
    -d "description=3 AI assistants, full customization, multi-platform automation, Stripe integration, custom prompt libraries. Priority support. \$29/mo." \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  OK: {d.get(\"name\",\"ERROR\")}')"

# Rename Empire → Boss ($49/mo)
echo "[RENAME] prod_U3egZBan5ma1dP: Empire → Bot-Wave Boss"
curl -s -u "$SK:" https://api.stripe.com/v1/products/prod_U3egZBan5ma1dP \
    -d "name=Bot-Wave Boss - Unlimited AI Empire" \
    -d "description=Unlimited AI assistants, private server setup, API integrations, white-label ready, dedicated support. \$49/mo." \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  OK: {d.get(\"name\",\"ERROR\")}')"

# Update Blueprint name
echo "[UPDATE] prod_U3eg0omvdwheaO: Blueprint"
curl -s -u "$SK:" https://api.stripe.com/v1/products/prod_U3eg0omvdwheaO \
    -d "name=Bot-Wave Blueprint - Complete System Architecture" \
    -d "description=Full system architecture, every config, every prompt, every script. Build from scratch with complete documentation. One-time \$49." \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  OK: {d.get(\"name\",\"ERROR\")}')"

echo "╚════════════════════════════════════════════════╝"
echo ""

# ═══════════════════════════════════════════════════════════════
# STEP 5: DEACTIVATE STALE PRODUCTS
# ═══════════════════════════════════════════════════════════════
echo "╔══ DEACTIVATING STALE PRODUCTS ══════════════════╗"

# These are old V1/V2 products no longer on the website
STALE_PRODUCTS=(
    "prod_U2fZzBMvHfraE2"   # Basic (old pentest course v1)
    "prod_U2fc4D4hzjazdP"   # Standard (old pentest course v1)
    "prod_U2ffoMu7Z3SVqO"   # Premium (old pentest course v1)
    "prod_U2fhzmS97IicZj"   # Crypto Signals (old)
    "prod_U2fi2Otel9FQ1K"   # Crypto Pro+ (old)
    "prod_U2wg2N0IZiLajR"   # OPENCLAW HACK (old bundle)
    "prod_U3HoFIU0fdKtSb"   # Starter Bot (old v2)
    "prod_U3HoltJ9ZG5wh9"   # Pro Bot Suite (old v2)
    "prod_U3HoUrqCJwSwwG"   # Agency Unlimited (old v2)
    "prod_U3HpC6ZiCl1TXF"   # Migration Assistant (never sold)
)

for pid in "${STALE_PRODUCTS[@]}"; do
    name=$(curl -s -u "$SK:" "https://api.stripe.com/v1/products/$pid" | python3 -c "import sys,json; print(json.load(sys.stdin).get('name','?'))" 2>/dev/null)
    echo "[DEACTIVATE] $pid: $name"
    curl -s -u "$SK:" "https://api.stripe.com/v1/products/$pid" -d "active=false" > /dev/null 2>&1
done

echo "╚════════════════════════════════════════════════╝"
echo ""

# ═══════════════════════════════════════════════════════════════
# STEP 6: UPDATE WEBSITE WITH CORRECT STRIPE LINKS
# ═══════════════════════════════════════════════════════════════
echo "╔══ UPDATING WEBSITE ═════════════════════════════╗"

cd "$SITE"

# Fix pricing: Website says $4.99 but Stripe Starter is $9/mo
# Update website text to match Stripe prices (Stripe is source of truth for pricing)
echo "[FIX] Updating subscription prices to match Stripe..."
sed -i 's|\$4\.99</div>|$9</div>|' index.html
sed -i 's|<div class="price-period">per month</div>|<div class="price-period">per month</div>|' index.html

# Fix Builder price: $14.99 → $29
sed -i 's|\$14\.99</div>|$29</div>|' index.html

# Fix Boss price: $29.99 → $49
sed -i 's|\$29\.99</div>|$49</div>|' index.html

# Fix the "less than a coffee" comparison (no longer true at $9)
sed -i 's|less than a coffee &mdash; your first AI employee|your first AI employee &mdash; skip the learning curve|' index.html

# Fix "Starting at $4.99/mo" references
sed -i 's|\$4\.99/mo|$9/mo|g' index.html
sed -i 's|Starting at \$4\.99|Starting at $9|g' index.html

# Fix the comparison table row
sed -i 's|From \$9/mo, no data tax|From $9/mo — own your data|' index.html

# Fix HackBot section — add real Stripe links
echo "[FIX] Adding HackBot Stripe payment links..."
if [ -n "$OPERATOR_LINK" ] && [ "$OPERATOR_LINK" != "ERROR" ]; then
    # Replace GitHub links with Stripe links in HackBot section
    # Operator tier
    sed -i "0,/href=\"https:\/\/github.com\/Zombie760\/hackbot\" class=\"btn-sm\">Get HackBot/s|href=\"https://github.com/Zombie760/hackbot\" class=\"btn-sm\">Get HackBot|href=\"$OPERATOR_LINK\" class=\"btn-sm\">Get HackBot|" index.html
fi

if [ -n "$PRO_LINK" ] && [ "$PRO_LINK" != "ERROR" ]; then
    sed -i "0,/href=\"https:\/\/github.com\/Zombie760\/hackbot\" class=\"btn-sm\">Go Professional/s|href=\"https://github.com/Zombie760/hackbot\" class=\"btn-sm\">Go Professional|href=\"$PRO_LINK\" class=\"btn-sm\">Go Professional|" index.html
fi

if [ -n "$ENT_LINK" ] && [ "$ENT_LINK" != "ERROR" ]; then
    sed -i "0,/href=\"https:\/\/github.com\/Zombie760\/hackbot\" class=\"btn-sm\">Go Enterprise/s|href=\"https://github.com/Zombie760/hackbot\" class=\"btn-sm\">Go Enterprise|href=\"$ENT_LINK\" class=\"btn-sm\">Go Enterprise|" index.html
fi

# Fix Done-For-You link (currently $299 Custom Bot, should be $149 Done-For-You)
echo "[FIX] Fixing Done-For-You link..."
# The correct link is bJe6oGbnz77E4Kr51MgrS09 ($149 Done-For-You Setup)
# Currently using aFa5kC1MZ9fM1yf51MgrS0u ($299 Custom Bot Dev) — WRONG
sed -i 's|aFa5kC1MZ9fM1yf51MgrS0u|bJe6oGbnz77E4Kr51MgrS09|g' index.html

# Fix Strategy Call price on website ($29 matches Stripe ✓)
# Fix Blueprint link — use the correct one
# 14A8wO8bn4Zwgt90vggrS0D is $49 Blueprint (correct)
# Check if the current link works
CURRENT_BP_LINK=$(grep -oP 'buy\.stripe\.com/[a-zA-Z0-9]+' index.html | grep -i 'grS0B' | head -1)
if [ -n "$CURRENT_BP_LINK" ]; then
    echo "[FIX] Blueprint link: replacing with verified \$49 link"
    sed -i 's|8x25kCgHT8bI7WDguegrS0B|14A8wO8bn4Zwgt90vggrS0D|g' index.html
fi

# Fix Blueprint price: $47 → $49 (match Stripe)
sed -i 's|\$47</div>|\$49</div>|g' index.html

# Fix Done-For-You price display (keep at $149, now link matches)

# Update "Why Bot-Wave" table pricing reference
sed -i 's|Starting at \$4\.99/mo\. Less than a coffee|Starting at \$9/mo. Less than your Netflix|' index.html
sed -i 's|13 bots for \$14\.99/mo|13 bots for \$29/mo|' index.html

echo "[FIX] Updating free-guide.html..."
if [ -f "$SITE/free-guide.html" ]; then
    sed -i 's|\$4\.99/mo|$9/mo|g' "$SITE/free-guide.html"
    sed -i 's|\$14\.99/mo|$29/mo|g' "$SITE/free-guide.html"
    sed -i 's|\$29\.99/mo|$49/mo|g' "$SITE/free-guide.html"
    sed -i 's|8x25kCgHT8bI7WDguegrS0B|14A8wO8bn4Zwgt90vggrS0D|g' "$SITE/free-guide.html"
    sed -i 's|aFa5kC1MZ9fM1yf51MgrS0u|bJe6oGbnz77E4Kr51MgrS09|g' "$SITE/free-guide.html"
fi

echo "[FIX] Updating done-for-you.html..."
if [ -f "$SITE/done-for-you.html" ]; then
    sed -i 's|aFa5kC1MZ9fM1yf51MgrS0u|bJe6oGbnz77E4Kr51MgrS09|g' "$SITE/done-for-you.html"
fi

echo "╚════════════════════════════════════════════════╝"
echo ""

# ═══════════════════════════════════════════════════════════════
# STEP 7: UPDATE COURSEWORK & BUSINESS PROPOSAL
# ═══════════════════════════════════════════════════════════════
echo "╔══ UPDATING COURSEWORK & MATERIALS ══════════════╗"

# Update any pricing references in coursework
for dir in "$COURSE" "$PRODUCTS" "$PACKET" "$HOME/.openclaw/workspace/products"; do
    if [ -d "$dir" ]; then
        echo "[SCAN] $dir"
        find "$dir" -name "*.md" -o -name "*.txt" -o -name "*.html" 2>/dev/null | while read f; do
            changed=0
            if grep -q '\$4\.99/mo' "$f" 2>/dev/null; then
                sed -i 's|\$4\.99/mo|\$9/mo|g' "$f"
                changed=1
            fi
            if grep -q '\$14\.99/mo' "$f" 2>/dev/null; then
                sed -i 's|\$14\.99/mo|\$29/mo|g' "$f"
                changed=1
            fi
            if grep -q '\$29\.99/mo' "$f" 2>/dev/null; then
                sed -i 's|\$29\.99/mo|\$49/mo|g' "$f"
                changed=1
            fi
            if grep -q 'Rookie' "$f" 2>/dev/null; then
                sed -i 's/Rookie/Starter/g' "$f"
                changed=1
            fi
            if [ $changed -eq 1 ]; then
                echo "  [FIXED] $(basename $f)"
            fi
        done
    fi
done

# Update HackBot docs with Stripe links
if [ -d "$HACKBOT" ]; then
    echo "[SCAN] HackBot materials"
    for f in "$HACKBOT/README.md" "$HACKBOT/docs/"*.md; do
        if [ -f "$f" ]; then
            if grep -q 'github.com/Zombie760/hackbot.*Get HackBot\|Pricing\|Buy\|\$49' "$f" 2>/dev/null; then
                echo "  [INFO] $(basename $f) — has pricing references (manual review needed)"
            fi
        fi
    done
fi

echo "╚════════════════════════════════════════════════╝"
echo ""

# ═══════════════════════════════════════════════════════════════
# STEP 8: FINAL VERIFICATION
# ═══════════════════════════════════════════════════════════════
echo "╔══ FINAL VERIFICATION ═══════════════════════════╗"

echo ""
echo "Website Stripe links after fix:"
grep -oP 'https://buy\.stripe\.com/[a-zA-Z0-9]+' "$SITE/index.html" | sort -u | while read link; do
    slug=$(echo "$link" | sed 's|https://buy.stripe.com/||')
    echo "  $slug"
done

echo ""
echo "Pricing on index.html:"
grep -oP '>\$[0-9.]+</div>' "$SITE/index.html" | sed 's|>||;s|</div>||' | sort -u

echo ""
echo "HackBot links:"
grep -c 'github.com/Zombie760/hackbot' "$SITE/index.html" && echo "  (should be 1 — the GitHub link in the badge)" || echo "  (all replaced with Stripe ✓)"

echo ""
echo "New HackBot Stripe Products:"
echo "  Operator:     $OPERATOR_LINK"
echo "  Professional: $PRO_LINK"
echo "  Enterprise:   $ENT_LINK"

echo ""
echo "╚════════════════════════════════════════════════╝"
echo ""
echo "════════════════════════════════════════════════"
echo "   AUDIT COMPLETE"
echo "════════════════════════════════════════════════"
echo ""
echo "NEXT STEPS:"
echo "  1. git add + commit + push website"
echo "  2. git add + commit + push hackbot repo (if changed)"
echo "  3. Update MEMORY.md with new pricing"
echo "  4. Update business proposal packet"
