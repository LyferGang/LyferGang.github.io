#!/bin/bash
# Full visual overhaul — website + HackBot repo + social media promo
# Single script, minimal API calls

set -euo pipefail

SITE="$HOME/lyfers-site"
HACKBOT="$HOME/sgk1904-brand/hackbot"
IMG="$SITE/img/generated"

echo "=== VISUAL OVERHAUL ==="

# ─── 1. UPDATE OG/TWITTER META IMAGES ───
echo "[1/6] Updating meta tags..."
cd "$SITE"
sed -i 's|img/banner-matrix.png|img/generated/sgk-logo-dark.png|g' index.html

# ─── 2. ADD HERO IMAGE + LOGO TO HERO SECTION ───
echo "[2/6] Adding hero image + logo..."

# Add hero background image style
sed -i 's|\.hero { min-height: 100vh; display: flex; align-items: center; justify-content: center; position: relative; padding: 6rem 2rem 3rem; background: radial-gradient(ellipse at 50% 30%, rgba(220,20,60,0.04), transparent 70%); }|.hero { min-height: 100vh; display: flex; align-items: center; justify-content: center; position: relative; padding: 6rem 2rem 3rem; background: url(img/generated/hero-muerte.png) center/cover no-repeat, radial-gradient(ellipse at 50% 30%, rgba(220,20,60,0.04), transparent 70%); } .hero::before { content: ""; position: absolute; inset: 0; background: rgba(8,8,8,0.82); z-index: 0; }|' index.html

# Add logo image before hero title
sed -i 's|<div class="hero-badge">AI Automation Platform — Built for Professionals</div>|<div style="margin-bottom:1.5rem;"><img src="img/generated/sgk-logo-dark.png" alt="Bot-Wave" style="max-width:500px;width:90%;filter:drop-shadow(0 0 30px rgba(220,20,60,0.3));"></div><div class="hero-badge">AI Automation Platform — Built for Professionals</div>|' index.html

# ─── 3. ADD HACKBOT BANNER IMAGE ───
echo "[3/6] Adding HackBot banner..."
sed -i 's|<h2 class="section-title" style="color:var(--crimson);">HackBot &mdash; Offensive Security Automation</h2>|<div style="text-align:center;margin-bottom:2rem;"><img src="img/generated/hackbot-banner.png" alt="HackBot" style="max-width:800px;width:100%;border-radius:var(--radius);border:1px solid var(--border);box-shadow:0 0 40px rgba(220,20,60,0.15);"></div><h2 class="section-title" style="color:var(--crimson);">HackBot &mdash; Offensive Security Automation</h2>|' index.html

# ─── 4. ADD IMAGES TO SECTIONS ───
echo "[4/6] Adding section images..."

# Add off-grid promo image to the "Who This Is For" section
sed -i 's|<h2 class="section-title">Who This Is For</h2>|<div style="text-align:center;margin-bottom:2rem;"><img src="img/generated/offgrid-ai-promo.png" alt="Off-Grid AI" style="max-width:700px;width:100%;border-radius:var(--radius);border:1px solid var(--border);opacity:0.9;"></div><h2 class="section-title">Who This Is For</h2>|' index.html

# Add pentest promo to HackBot section
sed -i 's|<div style="font-family:'\''JetBrains Mono'\'',monospace;font-size:0.7rem;color:var(--crimson);text-transform:uppercase;letter-spacing:2px;margin-bottom:0.5rem;">For Security Professionals</div>|<div style="font-family:'\''JetBrains Mono'\'',monospace;font-size:0.7rem;color:var(--crimson);text-transform:uppercase;letter-spacing:2px;margin-bottom:0.5rem;">For Security Professionals</div><div style="margin:1rem 0;"><img src="img/generated/hackbot-promo-pentest.png" alt="Professional Pentester" style="max-width:500px;width:100%;border-radius:var(--radius);opacity:0.85;"></div>|' index.html

# Add hardware hacking image near the HackBot Professional tier
sed -i 's|<p>Everything in Operator plus Flipper Zero integration, WiFi Pineapple remote toolkit, Proxmark3 RFID/NFC workflows, Sub-GHz frequency database, video walkthrough.</p>|<p>Everything in Operator plus Flipper Zero integration, WiFi Pineapple remote toolkit, Proxmark3 RFID/NFC workflows, Sub-GHz frequency database, video walkthrough.</p><div style="margin:0.8rem 0;"><img src="img/generated/hardware-hacking-promo.png" alt="Hardware Hacking" style="width:100%;border-radius:var(--radius);opacity:0.8;"></div>|' index.html

# Add AI empire promo to origin story section
sed -i 's|<h3>A Plumber, a Laptop, and a Few Days Off</h3>|<div style="margin-bottom:1.5rem;"><img src="img/generated/ai-empire-promo.png" alt="AI For Everyone" style="width:100%;border-radius:var(--radius);border:1px solid var(--border);"></div><h3>A Plumber, a Laptop, and a Few Days Off</h3>|' index.html

echo "[5/6] Creating social media promo HTML..."

# ─── 5. CREATE SOCIAL MEDIA PROMO (HTML → SCREENSHOT) ───
cat > "$SITE/promo-card.html" << 'PROMOEOF'
<!DOCTYPE html>
<html><head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@700;900&family=JetBrains+Mono:wght@400;700&family=Inter:wght@400;600;700&display=swap');
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { width: 1080px; height: 1080px; overflow: hidden; }
  .card {
    width: 1080px; height: 1080px;
    background: #080808;
    display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    position: relative;
    padding: 60px;
  }
  .card::before {
    content: '';
    position: absolute; inset: 0;
    background: radial-gradient(ellipse at 50% 30%, rgba(220,20,60,0.08), transparent 70%);
  }
  .card::after {
    content: '';
    position: absolute; inset: 8px;
    border: 2px solid rgba(220,20,60,0.3);
    border-radius: 4px;
  }
  .logo { max-width: 700px; margin-bottom: 30px; filter: drop-shadow(0 0 20px rgba(220,20,60,0.4)); position: relative; z-index: 1; }
  .tagline {
    font-family: 'Cinzel', serif;
    font-size: 38px; font-weight: 900;
    color: #dc143c;
    text-align: center;
    letter-spacing: 6px;
    text-transform: uppercase;
    margin-bottom: 20px;
    position: relative; z-index: 1;
  }
  .subtitle {
    font-family: 'Inter', sans-serif;
    font-size: 24px; font-weight: 600;
    color: #e8dcc8;
    text-align: center;
    max-width: 800px;
    line-height: 1.6;
    margin-bottom: 30px;
    position: relative; z-index: 1;
  }
  .subtitle strong { color: #d4af37; }
  .features {
    display: flex; gap: 30px;
    justify-content: center;
    flex-wrap: wrap;
    margin-bottom: 30px;
    position: relative; z-index: 1;
  }
  .feat {
    background: rgba(220,20,60,0.1);
    border: 1px solid rgba(220,20,60,0.3);
    padding: 12px 24px;
    border-radius: 3px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 16px;
    color: #dc143c;
    letter-spacing: 2px;
    text-transform: uppercase;
  }
  .cta {
    font-family: 'Cinzel', serif;
    font-size: 28px; font-weight: 700;
    color: #d4af37;
    text-align: center;
    letter-spacing: 3px;
    margin-bottom: 15px;
    position: relative; z-index: 1;
  }
  .url {
    font-family: 'JetBrains Mono', monospace;
    font-size: 20px;
    color: #8a7a6a;
    letter-spacing: 1px;
    position: relative; z-index: 1;
  }
  .url strong { color: #e8dcc8; }
</style>
</head><body>
<div class="card">
  <img src="img/generated/sgk-logo-dark.png" alt="Bot-Wave" class="logo">
  <div class="tagline">AI For The Rest of Us</div>
  <div class="subtitle">
    <strong>100% Free. 100% Private. 100% Yours.</strong><br>
    13 AI agents running your business 24/7.<br>
    No Google. No Amazon. No monthly fees.
  </div>
  <div class="features">
    <div class="feat">Zero Cloud</div>
    <div class="feat">Zero Tracking</div>
    <div class="feat">$0.02/Day</div>
  </div>
  <div class="cta">Try Our Free AI Bot Today</div>
  <div class="url"><strong>zombie760.github.io</strong> &nbsp;|&nbsp; @CaptainObvious_bot on Telegram</div>
</div>
</body></html>
PROMOEOF

# Also create HackBot-specific promo card
cat > "$SITE/promo-hackbot.html" << 'HACKPROMOEOF'
<!DOCTYPE html>
<html><head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@700;900&family=JetBrains+Mono:wght@400;700&family=Inter:wght@400;600;700&display=swap');
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { width: 1080px; height: 1080px; overflow: hidden; }
  .card {
    width: 1080px; height: 1080px;
    background: #080808;
    position: relative;
    display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    padding: 50px;
  }
  .card::before {
    content: '';
    position: absolute; inset: 0;
    background: url('img/generated/hackbot-banner.png') center/cover;
    opacity: 0.25;
  }
  .card::after {
    content: '';
    position: absolute; inset: 8px;
    border: 2px solid rgba(220,20,60,0.4);
    border-radius: 4px;
  }
  .badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 14px;
    color: #dc143c;
    letter-spacing: 4px;
    text-transform: uppercase;
    background: rgba(220,20,60,0.15);
    border: 1px solid rgba(220,20,60,0.3);
    padding: 8px 24px;
    border-radius: 2px;
    margin-bottom: 25px;
    position: relative; z-index: 1;
  }
  .title {
    font-family: 'Cinzel', serif;
    font-size: 72px; font-weight: 900;
    color: #dc143c;
    letter-spacing: 8px;
    text-shadow: 0 0 40px rgba(220,20,60,0.5);
    margin-bottom: 15px;
    position: relative; z-index: 1;
  }
  .sub {
    font-family: 'Cinzel', serif;
    font-size: 24px; font-weight: 700;
    color: #d4af37;
    letter-spacing: 4px;
    margin-bottom: 30px;
    position: relative; z-index: 1;
  }
  .desc {
    font-family: 'Inter', sans-serif;
    font-size: 22px;
    color: #e8dcc8;
    text-align: center;
    max-width: 800px;
    line-height: 1.7;
    margin-bottom: 30px;
    position: relative; z-index: 1;
  }
  .desc strong { color: #dc143c; }
  .features {
    display: flex; gap: 20px; flex-wrap: wrap;
    justify-content: center;
    margin-bottom: 30px;
    position: relative; z-index: 1;
  }
  .feat {
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    color: #e8dcc8;
    background: rgba(220,20,60,0.12);
    border: 1px solid rgba(220,20,60,0.25);
    padding: 8px 16px;
    border-radius: 2px;
    letter-spacing: 1px;
  }
  .price {
    font-family: 'Cinzel', serif;
    font-size: 32px; font-weight: 900;
    color: #d4af37;
    margin-bottom: 10px;
    position: relative; z-index: 1;
  }
  .url {
    font-family: 'JetBrains Mono', monospace;
    font-size: 18px;
    color: #8a7a6a;
    position: relative; z-index: 1;
  }
  .url strong { color: #e8dcc8; }
</style>
</head><body>
<div class="card">
  <div class="badge">Offensive Security Automation</div>
  <div class="title">HACKBOT</div>
  <div class="sub">Your AI Red Team in Your Pocket</div>
  <div class="desc">
    23 one-word attack scripts. <strong>Uncensored local AI.</strong><br>
    Flipper Zero. WiFi Pineapple. Proxmark3.<br>
    Zero cloud. Zero logs. Zero content filters.
  </div>
  <div class="features">
    <div class="feat">RECON</div>
    <div class="feat">EXPLOIT</div>
    <div class="feat">LATERAL</div>
    <div class="feat">PERSIST</div>
    <div class="feat">EXFIL</div>
    <div class="feat">EVASION</div>
    <div class="feat">OSINT</div>
    <div class="feat">RF/NFC</div>
  </div>
  <div class="price">Starting at $49</div>
  <div class="url"><strong>github.com/Zombie760/hackbot</strong></div>
</div>
</body></html>
HACKPROMOEOF

echo "[6/6] Updating HackBot README with images..."

# ─── 6. UPDATE HACKBOT REPO README WITH BANNER ───
# Copy images to hackbot repo for GitHub display
mkdir -p "$HACKBOT/img"
cp "$IMG/hackbot-banner.png" "$HACKBOT/img/"
cp "$IMG/hackbot-promo-pentest.png" "$HACKBOT/img/"
cp "$IMG/hardware-hacking-promo.png" "$HACKBOT/img/"
cp "$IMG/sgk-logo-dark.png" "$HACKBOT/img/"

# Add banner to top of README
cd "$HACKBOT"
if ! grep -q 'hackbot-banner.png' README.md; then
    sed -i '1s|^|<p align="center"><img src="img/hackbot-banner.png" alt="HackBot" width="800"></p>\n\n|' README.md
fi

# Add hardware image to the RF section
if ! grep -q 'hardware-hacking-promo.png' README.md; then
    sed -i '/### Wireless & RF/a\\n<p align="center"><img src="img/hardware-hacking-promo.png" alt="Hardware Hacking" width="600"></p>' README.md
fi

# Add pentest promo image
if ! grep -q 'hackbot-promo-pentest.png' README.md; then
    sed -i '/## Architecture/i\\n<p align="center"><img src="img/hackbot-promo-pentest.png" alt="Professional Pentesting" width="600"></p>\n' README.md
fi

echo ""
echo "=== OVERHAUL COMPLETE ==="
echo ""
echo "Files updated:"
echo "  - $SITE/index.html (hero bg, logo, section images, HackBot banner, meta tags)"
echo "  - $SITE/promo-card.html (Instagram/Facebook promo — screenshot at 1080x1080)"
echo "  - $SITE/promo-hackbot.html (HackBot promo card — screenshot at 1080x1080)"
echo "  - $HACKBOT/README.md (banner + section images)"
echo "  - $HACKBOT/img/ (4 images copied)"
echo ""
echo "Next: Push to GitHub"
