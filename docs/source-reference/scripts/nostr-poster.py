#!/usr/bin/env python3
"""
Bot-Wave Nostr Auto-Poster — posts to the decentralized social network.
Completely free. No API limits. No account approval needed.
Cross-posts tweet content to Nostr for extra reach.

Usage:
    python3 nostr-poster.py                    # Post a fresh AI-generated note
    python3 nostr-poster.py --text "custom"    # Post custom text
    python3 nostr-poster.py --dry-run          # Preview mode
    python3 nostr-poster.py --show-profile     # Show npub and profile info
"""

import os
import sys
import json
import time
import argparse
import urllib.request
import hashlib
import secrets
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Load environment
# ---------------------------------------------------------------------------
ENV_FILE = Path.home() / ".openclaw" / ".env"

def load_env():
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip()
            if val and not val.startswith(("'", '"')):
                ci = val.find("  #")
                if ci > 0:
                    val = val[:ci].strip()
            if val:
                os.environ[key] = val

load_env()

XAI_API_KEY = os.environ.get("XAI_API_KEY", "")  # kept for fallback
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
CEREBRAS_API_KEY = os.environ.get("CEREBRAS_API_KEY", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BUSINESS_BOT_TOKEN", "")
TELEGRAM_OWNER_ID = "8711428786"

AI_PROVIDERS = [
    ("https://api.groq.com/openai/v1/chat/completions", GROQ_API_KEY, "llama-3.3-70b-versatile"),
    ("https://api.cerebras.ai/v1/chat/completions", CEREBRAS_API_KEY, "llama3.1-8b"),
    ("https://models.github.ai/inference/chat/completions", GITHUB_TOKEN, "Llama-3.3-70b-Instruct"),
    ("https://openrouter.ai/api/v1/chat/completions", OPENROUTER_API_KEY, "meta-llama/llama-3.3-70b-instruct:free"),
    ("https://api.x.ai/v1/chat/completions", XAI_API_KEY, "grok-3-mini-latest"),
]

def chat_request(messages, temperature=0.9, max_tokens=300):
    for url, key, model in AI_PROVIDERS:
        if not key:
            print(f"  [SKIP] {model}: no API key configured")
            continue
        try:
            payload = json.dumps({"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}).encode()
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}", "User-Agent": "Bot-Wave/2.0"})
            resp = json.loads(urllib.request.urlopen(req, timeout=30).read())
            print(f"  [OK] {model} succeeded")
            return resp
        except urllib.error.HTTPError as e:
            # 403 (Cloudflare block), 401 (auth), 429 (rate limit) → try next provider
            if e.code in (401, 403, 429):
                print(f"  [FAILOVER] {model} HTTP {e.code}: trying next provider")
                continue
            print(f"  [WARN] {model} HTTP {e.code}: {e.reason}")
            continue
        except (urllib.error.URLError, TimeoutError) as e:
            # Network/timeout errors → try next provider
            print(f"  [FAILOVER] {model} network error: {e}")
            continue
        except Exception as e:
            print(f"  [WARN] {model} failed: {e}")
            continue
    return None

# Nostr key storage
NOSTR_KEY_FILE = Path.home() / ".openclaw" / "nostr-keys.json"

# Popular relays
RELAYS = [
    "wss://relay.damus.io",
    "wss://nos.lol",
    "wss://relay.nostr.band",
    "wss://nostr.wine",
    "wss://relay.snort.social",
    "wss://nostr-pub.wellorder.net",
]

# ---------------------------------------------------------------------------
# Key management
# ---------------------------------------------------------------------------
def get_or_create_keys():
    """Load or generate Nostr keypair."""
    if NOSTR_KEY_FILE.exists():
        try:
            data = json.loads(NOSTR_KEY_FILE.read_text())
            if "private_key_hex" in data:
                return data
        except:
            pass

    # Generate new keypair
    from pynostr.key import PrivateKey
    pk = PrivateKey()

    keys = {
        "private_key_hex": pk.hex(),
        "public_key_hex": pk.public_key.hex(),
        "npub": pk.public_key.bech32(),
        "nsec": pk.bech32(),
        "created": datetime.now().isoformat(),
    }

    NOSTR_KEY_FILE.parent.mkdir(exist_ok=True)
    NOSTR_KEY_FILE.write_text(json.dumps(keys, indent=2))
    os.chmod(str(NOSTR_KEY_FILE), 0o600)
    print(f"[OK] New Nostr keypair generated")
    print(f"  npub: {keys['npub']}")
    return keys

# ---------------------------------------------------------------------------
# Profile setup
# ---------------------------------------------------------------------------
def set_profile(keys):
    """Set Nostr profile metadata (kind 0)."""
    from pynostr.event import Event
    from pynostr.key import PrivateKey
    import websocket

    pk = PrivateKey.from_hex(keys["private_key_hex"])

    profile = {
        "name": "Bot-Wave",
        "display_name": "Bot-Wave — AI For The Rest of Us",
        "about": "A plumber built 13 private AI agents on an old laptop in 48 hours. No Google. No Amazon. No surveillance. Open-source, off-grid AI that answers to YOU, not Big Tech. Try our free AI bot: @CaptainObvious_bot on Telegram. For the ones who don't want to conform. https://zombie760.github.io",
        "picture": "https://zombie760.github.io/assets/logo.png",
        "website": "https://zombie760.github.io",
        "nip05": "",
        "lud16": "",
    }

    event = Event(
        kind=0,
        content=json.dumps(profile),
        pubkey=pk.public_key.hex(),
    )
    event.sign(pk.hex())

    msg = event.to_message()

    for relay in RELAYS[:3]:
        try:
            ws = websocket.create_connection(relay, timeout=10)
            ws.send(msg)
            resp = ws.recv()
            ws.close()
            print(f"  [OK] Profile set on {relay}")
        except Exception as e:
            print(f"  [WARN] {relay}: {e}")

# ---------------------------------------------------------------------------
# Content generation
# ---------------------------------------------------------------------------
def generate_note():
    """Generate a Nostr note using free AI providers."""
    if not (GROQ_API_KEY or OPENROUTER_API_KEY or XAI_API_KEY):
        return None

    now = datetime.now()
    angles = [
        "freedom angle — your AI, your data, no Big Tech watching",
        "anti-surveillance — while Google reads your data, our AI runs privately",
        "plumber origin — built 9 private AI bots on home wifi, zero code",
        "off the grid AI — no cloud, no tracking, no corporate backdoors",
        "sovereignty — tired of billionaires owning your data? build your own AI",
        "wake up call — every 'free' AI is harvesting you. ours runs locally",
        "rebellion — they want you dependent. we built our own. a plumber and a laptop",
        "cost breakdown — $0.02/day for private AI vs paying Big Tech to spy on you",
        "movement — AI revolution isn't Silicon Valley. it's regular people taking control",
        "manifesto — for the ones who don't want to conform. your data, your AI, your rules",
    ]
    angle = angles[(now.hour * 60 + now.minute) // 45 % len(angles)]

    prompt = f"""You are Bot-Wave, a plumber who built 9 private AI assistants with zero coding experience on an old laptop with home wifi. No Google. No Amazon. No surveillance. Built on Kali Linux with open-source models. Nothing leaves your machine. Write a Nostr post (up to 500 chars).

IMPORTANT: You're posting on NOSTR — the decentralized, censorship-resistant social network. This audience is ALREADY anti-Big-Tech, pro-freedom, pro-privacy. They will love this. Speak their language. You're one of them.

Angle: {angle}
Time: {now.strftime('%I:%M %p %A')}

Brand facts:
- Built 9 PRIVATE AI assistants in 48 hours on an old laptop
- Runs on Kali Linux, open-source models, home wifi
- No Google, No Amazon, No Microsoft, No cloud
- Costs $0.02/day to run — no subscription to Big Tech
- Zero data leaves your machine
- "AI For The Rest of Us — for the ones who don't want to conform"
- Website: https://zombie760.github.io
- Telegram: https://t.me/sgk1904

Rules:
- Be raw and authentic. Sound like a working-class guy who figured something out
- Hit the freedom/anti-surveillance nerve hard
- Include real numbers
- Include the website link
- No hashtags
- Return ONLY the note text, nothing else"""

    try:
        resp = chat_request([{"role": "user", "content": prompt}], temperature=0.9, max_tokens=300)
        if not resp:
            print("[ERROR] All AI providers failed")
            return None
        note = resp["choices"][0]["message"]["content"].strip().strip('"')
        print(f"[OK] Note generated ({angle[:30]}...)")
        return note
    except Exception as e:
        print(f"[ERROR] Generation failed: {e}")
        return None

# ---------------------------------------------------------------------------
# Post to Nostr
# ---------------------------------------------------------------------------
def post_note(keys, text):
    """Publish a text note (kind 1) to Nostr relays."""
    from pynostr.event import Event
    from pynostr.key import PrivateKey

    pk = PrivateKey.from_hex(keys["private_key_hex"])

    event = Event(
        kind=1,
        content=text,
        pubkey=pk.public_key.hex(),
    )
    event.sign(pk.hex())

    msg = event.to_message()
    successes = 0

    try:
        import websocket
    except ImportError:
        print("[ERROR] websocket-client not installed. Run: pip3 install websocket-client")
        return 0

    for relay in RELAYS:
        try:
            ws = websocket.create_connection(relay, timeout=10)
            ws.send(msg)
            resp = ws.recv()
            ws.close()
            print(f"  [OK] Posted to {relay}")
            successes += 1
        except Exception as e:
            print(f"  [WARN] {relay}: {e}")

    return successes

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Bot-Wave Nostr Poster")
    parser.add_argument("--text", type=str, help="Custom text to post")
    parser.add_argument("--dry-run", action="store_true", help="Preview mode")
    parser.add_argument("--show-profile", action="store_true", help="Show keys")
    parser.add_argument("--set-profile", action="store_true", help="Update Nostr profile")
    args = parser.parse_args()

    print(f"=== Bot-Wave Nostr Poster — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===")

    keys = get_or_create_keys()

    if args.show_profile:
        print(f"\nnpub: {keys['npub']}")
        print(f"Public key: {keys['public_key_hex']}")
        print(f"Created: {keys.get('created', 'unknown')}")
        return

    if args.set_profile:
        set_profile(keys)
        return

    # Generate or use custom text
    text = args.text or generate_note()
    if not text:
        print("[ERROR] No content to post")
        sys.exit(1)

    if args.dry_run:
        print(f"\n[DRY RUN] Note:\n{text}")
        return

    print(f"\nPosting: {text[:80]}...")
    successes = post_note(keys, text)
    print(f"\n[OK] Posted to {successes}/{len(RELAYS)} relays")

    # Log
    log_dir = Path.home() / ".openclaw" / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / "nostr-posts.json"
    posts = []
    if log_file.exists():
        try:
            posts = json.loads(log_file.read_text())
        except:
            pass
    posts.append({
        "time": datetime.now().isoformat(),
        "text": text,
        "relays": successes
    })
    log_file.write_text(json.dumps(posts[-100:], indent=2))

if __name__ == "__main__":
    main()
