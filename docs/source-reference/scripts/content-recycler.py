#!/usr/bin/env python3
"""
Bot-Wave Content Recycler — repurposes top content across all platforms.

Takes existing content and transforms it for different platforms:
  - Telegram post → Twitter thread → Reddit post → Nostr note
  - Long-form → bullet points → one-liner → image caption
  - Fresh angles on proven content = 4x the reach

Usage:
    python3 content-recycler.py                 # Auto-recycle recent content
    python3 content-recycler.py --source "text"  # Recycle specific text
    python3 content-recycler.py --dry-run        # Preview without posting

Cron (daily 3pm):
    0 15 * * * /usr/bin/python3 /home/gringo/.openclaw/scripts/content-recycler.py >> /home/gringo/.openclaw/logs/recycler.log 2>&1
"""

import os
import sys
import json
import time
import random
import urllib.request
import urllib.error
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

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
CEREBRAS_API_KEY = os.environ.get("CEREBRAS_API_KEY", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
XAI_API_KEY = os.environ.get("XAI_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_OWNER_ID = "8711428786"

CONTENT_LOG = Path.home() / ".openclaw" / "logs" / "recycled-content.json"

AI_PROVIDERS = [
    ("https://api.groq.com/openai/v1/chat/completions", GROQ_API_KEY, "llama-3.3-70b-versatile"),
    ("https://api.cerebras.ai/v1/chat/completions", CEREBRAS_API_KEY, "llama3.1-8b"),
    ("https://models.github.ai/inference/chat/completions", GITHUB_TOKEN, "Llama-3.3-70b-Instruct"),
    ("https://openrouter.ai/api/v1/chat/completions", OPENROUTER_API_KEY, "meta-llama/llama-3.3-70b-instruct:free"),
    ("https://api.x.ai/v1/chat/completions", XAI_API_KEY, "grok-3-mini-latest"),
]

# Platform templates
PLATFORMS = {
    "twitter_thread": {
        "name": "Twitter Thread (3-5 tweets)",
        "prompt": """Rewrite this content as a Twitter thread (3-5 tweets).

ORIGINAL: "{content}"

Rules:
- First tweet is the hook (must stop scrolling)
- Each tweet under 270 chars
- Last tweet = CTA: https://zombie760.github.io or DM @sgk1904
- Use numbers and specifics (13 AI agents, 48 hours, $0 API costs)
- No hashtags. Sound human.
- Format each tweet on its own line starting with 1/ 2/ 3/ etc.

Return ONLY the thread, nothing else.""",
        "max_tokens": 400,
    },
    "twitter_single": {
        "name": "Twitter Single (viral one-liner)",
        "prompt": """Turn this content into ONE viral tweet (under 270 chars).

ORIGINAL: "{content}"

Rules:
- Punchy, specific, contrarian or surprising
- Include one real stat (13 agents, 48 hours, $0/month, 90+ daily actions)
- End with link: https://zombie760.github.io
- No hashtags. No emojis. Bold claim.

Return ONLY the tweet, nothing else.""",
        "max_tokens": 100,
    },
    "reddit_post": {
        "name": "Reddit Post (r/SideProject style)",
        "prompt": """Rewrite this content as a Reddit post for r/SideProject or r/EntrepreneurRideAlong.

ORIGINAL: "{content}"

Rules:
- Title: practitioner angle, specific result
- Body: 200-400 words, first person, authentic
- Include real details: plumber, zero coding, $300 laptop, 48 hours, 13 AI bots
- End with: "Happy to share more details if anyone's interested."
- Sound like a real person sharing their project, NOT a sales pitch
- NO links in body (against Reddit rules for new accounts)

Format:
TITLE: [title here]

[body here]

Return ONLY the post, nothing else.""",
        "max_tokens": 500,
    },
    "telegram_post": {
        "name": "Telegram Channel Post",
        "prompt": """Rewrite this content as a Telegram channel post.

ORIGINAL: "{content}"

Rules:
- Under 400 chars
- Hook + 2-3 lines of value + CTA
- CTA: DM @sgk1904 or visit https://zombie760.github.io
- 1-2 emojis max
- Professional but approachable

Return ONLY the post, nothing else.""",
        "max_tokens": 150,
    },
    "nostr_note": {
        "name": "Nostr Note (decentralized)",
        "prompt": """Rewrite this content as a Nostr note.

ORIGINAL: "{content}"

Rules:
- Under 300 chars (Nostr is like Twitter)
- Emphasize: open source, self-hosted, privacy-first, no big tech
- These resonate with Nostr audience: sovereignty, freedom, decentralization
- Link: https://zombie760.github.io
- No hashtags needed

Return ONLY the note, nothing else.""",
        "max_tokens": 100,
    },
}

# Source content bank (proven angles)
CONTENT_BANK = [
    "I'm a plumber. Zero coding experience. Built 13 AI bots in 48 hours on a $300 laptop. They run my entire business while I sleep — content creation, lead nurturing, market research, social posting. Total API cost: $0/month. Everything runs on free-tier APIs.",
    "My 13 AI agents ran 90+ automated actions today. Content posted to 4 platforms. Leads scored and followed up. Market intel gathered. Revenue tracked. I didn't touch a keyboard. This is what AI automation actually looks like for small businesses.",
    "The tech world built AI for themselves. We're bringing it to everyone else. If a plumber can build a 13-bot AI empire in 48 hours, imagine what it can do for your business. Plans from $9/mo.",
    "People pay agencies $25K-$100K for AI automation. I built mine for $0 in API costs. The tools are all free and open source. The value isn't the code — it's knowing how to put the pieces together. That's what we teach.",
    "5 different AI providers. 4 different model architectures. 9 automated bots. All running in harmony on one $300 laptop. No cloud servers. No monthly API bills. This is AI sovereignty — your data, your models, your rules.",
]


def ai_generate(prompt, max_tokens=300):
    """Generate content with failover across all providers."""
    for url, key, model in AI_PROVIDERS:
        if not key:
            continue
        try:
            payload = json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.85,
                "max_tokens": max_tokens
            }).encode()
            req = urllib.request.Request(
                url, data=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}",
                    "User-Agent": "Bot-Wave-Recycler/1.0"
                }
            )
            resp = json.loads(urllib.request.urlopen(req, timeout=30).read())
            content = resp["choices"][0]["message"]["content"].strip().strip('"')
            return content
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                continue
            continue
        except Exception:
            continue
    return None


def notify(msg):
    if not TELEGRAM_BOT_TOKEN:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = json.dumps({
        "chat_id": TELEGRAM_OWNER_ID,
        "text": msg[:4096],
        "parse_mode": "HTML"
    }).encode()
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "User-Agent": "Bot-Wave-Recycler/1.0"}
    )
    try:
        urllib.request.urlopen(req, timeout=15)
    except Exception:
        pass


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Bot-Wave Content Recycler")
    parser.add_argument("--source", type=str, help="Custom source text to recycle")
    parser.add_argument("--platform", type=str, choices=list(PLATFORMS.keys()),
                       help="Single platform only")
    parser.add_argument("--dry-run", action="store_true", help="Preview only")
    parser.add_argument("--silent", action="store_true", help="No Telegram notification")
    args = parser.parse_args()

    print(f"=== Bot-Wave Content Recycler — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===\n")

    # Pick source content
    source = args.source or random.choice(CONTENT_BANK)
    print(f"[SOURCE] {source[:80]}...\n")

    # Select platforms
    platforms = {args.platform: PLATFORMS[args.platform]} if args.platform else PLATFORMS

    # Generate for each platform
    results = {}
    for platform_id, config in platforms.items():
        print(f"[{config['name']}] Generating...")
        prompt = config["prompt"].format(content=source)
        content = ai_generate(prompt, config["max_tokens"])

        if content:
            results[platform_id] = content
            print(f"  \u2705 Generated ({len(content)} chars)")
            print(f"  Preview: {content[:100]}...")
        else:
            print(f"  \u274c Failed — all providers exhausted")
        print()
        time.sleep(1)

    if not results:
        print("[ERROR] No content generated. Check API keys.")
        return

    # Display all results
    print(f"\n{'='*60}")
    print(f"RECYCLED CONTENT ({len(results)} platforms)\n")
    for platform_id, content in results.items():
        name = PLATFORMS[platform_id]["name"]
        print(f"--- {name} ---")
        print(content)
        print()

    # Save to log
    CONTENT_LOG.parent.mkdir(exist_ok=True)
    log = []
    if CONTENT_LOG.exists():
        try:
            log = json.loads(CONTENT_LOG.read_text())
        except Exception:
            pass
    log.append({
        "ts": datetime.now().isoformat(),
        "source": source[:200],
        "platforms": list(results.keys()),
        "content": {k: v[:200] for k, v in results.items()},
    })
    log = log[-100:]
    CONTENT_LOG.write_text(json.dumps(log, indent=2))

    # Send to owner
    if not args.silent and not args.dry_run:
        lines = [f"<b>\u267b\ufe0f CONTENT RECYCLED — {len(results)} platforms</b>", ""]
        for platform_id, content in results.items():
            name = PLATFORMS[platform_id]["name"]
            lines.append(f"<b>{name}:</b>")
            lines.append(content[:300])
            lines.append("")
        lines.append("<i>Copy-paste ready. Go post.</i>")
        notify("\n".join(lines))
        print("[OK] Content pack sent to owner via Telegram")


if __name__ == "__main__":
    main()
