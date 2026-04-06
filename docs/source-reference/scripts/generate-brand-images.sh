#!/bin/bash
# Generate all brand images in one script — API conservation
# Uses xAI grok-imagine-image-pro with b64_json response

set -euo pipefail

XAI_API_KEY=$(grep XAI_API_KEY ~/.openclaw/.env | cut -d= -f2 | tr -d "'" | tr -d '"')
OUT_DIR="$HOME/lyfers-site/img/generated"
mkdir -p "$OUT_DIR"

generate_image() {
    local name="$1"
    local prompt="$2"
    local outfile="$OUT_DIR/$name"

    if [[ -f "$outfile" ]]; then
        echo "[SKIP] $name already exists"
        return 0
    fi

    echo "[GEN] $name ..."

    local response
    response=$(curl -s -X POST "https://api.x.ai/v1/images/generations" \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $XAI_API_KEY" \
        -d "$(cat <<JSONEOF
{
    "model": "grok-imagine-image-pro",
    "prompt": "$prompt",
    "n": 1,
    "response_format": "b64_json"
}
JSONEOF
)")

    # Check for errors
    if echo "$response" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('error',''))" 2>/dev/null | grep -q .; then
        local err
        err=$(echo "$response" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('error',''))" 2>/dev/null)
        if [[ -n "$err" && "$err" != "None" && "$err" != "" ]]; then
            echo "[ERROR] $name: $err"
            return 1
        fi
    fi

    # Extract b64 and decode
    echo "$response" | python3 -c "
import sys, json, base64
data = json.load(sys.stdin)
if 'data' in data and len(data['data']) > 0:
    b64 = data['data'][0].get('b64_json','')
    if b64:
        sys.stdout.buffer.write(base64.b64decode(b64))
        print('', file=sys.stderr)
    else:
        print('No b64_json in response', file=sys.stderr)
        sys.exit(1)
else:
    print(f'Unexpected response: {str(data)[:200]}', file=sys.stderr)
    sys.exit(1)
" > "$outfile" 2>/tmp/img_err.txt

    if [[ -f "$outfile" && $(stat -c%s "$outfile" 2>/dev/null || echo 0) -gt 1000 ]]; then
        local size
        size=$(du -h "$outfile" | cut -f1)
        echo "[OK] $name ($size)"
    else
        echo "[FAIL] $name — check /tmp/img_err.txt"
        cat /tmp/img_err.txt 2>/dev/null
        rm -f "$outfile"
        return 1
    fi
}

echo "=== Bot-Wave Brand Image Generation ==="
echo ""

# 1. HackBot banner — cybersecurity + Santa Muerte fusion
generate_image "hackbot-banner.png" \
    "Wide cinematic banner for a cybersecurity product called HackBot. Dark background with deep crimson and gold accents. Center shows a hooded skeleton figure (Santa Muerte style) sitting at a computer terminal with green code cascading on screens. Surrounded by digital circuit board patterns merging with Mexican Day of the Dead sugar skull motifs. Roses and binary code intertwined. Professional and menacing. Widescreen 16:9 composition. No text."

# 2. Hero image — Santa Muerte hacker
generate_image "hero-muerte.png" \
    "Dramatic portrait of Santa Muerte as a hacker. Female skeleton figure wearing a hooded black cloak, with ornate golden crown and roses. She holds a glowing laptop emanating crimson light. Background is dark with floating holographic code, lock icons, and network diagrams. Chicano art style with fine line work. Sacred heart glowing on her chest. Cinematic lighting, dark moody atmosphere. High detail digital art."

# 3. Dark logo background — for website header
generate_image "sgk-logo-dark.png" \
    "The letters Bot-Wave in massive bold 3D chrome letters on a pure black background. Each letter is filled with intricate Chicano tattoo art — Santa Muerte faces, sugar skulls with roses, sacred hearts with flames, lowrider cars, praying hands with rosary beads, playing cards, dice. The tattoo art inside the letters is highly detailed like a tattoo sleeve. Gold and crimson color highlights on the chrome edges. Dark cinematic lighting. Logo style centered composition."

# 4. AI Empire promo — blue collar / JRE audience
generate_image "ai-empire-promo.png" \
    "A hardworking blue collar man in work boots and flannel shirt standing confidently next to a glowing AI hologram assistant. American workshop garage setting with tools on pegboard walls. The AI appears as a helpful golden holographic figure emerging from a smartphone. Warm lighting, empowering mood. Represents everyday working people using advanced AI technology. Cinematic composition, realistic style. No text."

# 5. Product card background — dark tech aesthetic
generate_image "card-bg-muerte.png" \
    "Seamless dark background pattern combining circuit board traces with Day of the Dead sugar skull motifs and roses. Subtle crimson and gold accents on black. Low opacity decorative pattern suitable as a card or section background. Elegant and professional. Tileable texture design."

# 6. HackBot promo — pentester appeal
generate_image "hackbot-promo-pentest.png" \
    "Professional cybersecurity operator working at a multi-monitor command center. Dark room lit by screen glow showing terminal windows with code, network maps, and security dashboards. The operator wears a black hoodie. Santa Muerte figurine sits on the desk as a good luck charm. Realistic cinematic photography style. Dark, professional, tactical atmosphere. Represents elite penetration testing. No text."

# 7. Off-grid AI promo — Shawn Ryan / JRE appeal
generate_image "offgrid-ai-promo.png" \
    "A rugged American man sitting at a cabin desk with a laptop running a local AI chatbot. No internet cables visible. An ethernet cable is dramatically unplugged and coiled on the desk. American flag on the wall. The laptop screen glows with a chat interface. Mood is independence and self-reliance. Warm cabin lighting with shadows. Represents freedom from Big Tech surveillance. Cinematic realistic style. No text."

# 8. Flipper Zero / hardware hacking promo
generate_image "hardware-hacking-promo.png" \
    "Close-up of hands holding a small electronic hacking device (like Flipper Zero) next to a hotel door lock. Dark dramatic lighting with crimson accent lights. Circuit board patterns visible in the background. Professional cybersecurity assessment aesthetic. Clean, sharp, tactical photography style. No text."

echo ""
echo "=== Generation Complete ==="
ls -lh "$OUT_DIR/"
