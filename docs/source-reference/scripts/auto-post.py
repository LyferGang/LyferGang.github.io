#!/usr/bin/env python3
"""
Bot-Wave Content Machine — AI-generated tweets with images every 45 min,
daily Telegram channel posts, Reddit when ready. Full autopilot.

Usage:
    python3 auto-post.py                # Single tweet + image (for cron every 45 min)
    python3 auto-post.py --burst        # Full burst: thread + singles + channel post
    python3 auto-post.py --channel      # Telegram channel post only
    python3 auto-post.py --dry-run      # Generate content but don't post
    python3 auto-post.py --reddit       # Reddit only (when account is ready)
"""

import os
import sys
import json
import time
import random
import argparse
import hashlib
import tempfile
import urllib.request
import urllib.parse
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
                comment_idx = val.find("  #")
                if comment_idx > 0:
                    val = val[:comment_idx].strip()
            if val:
                os.environ[key] = val

load_env()

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
# Load social/payment keys from encrypted vault (never from .env)
sys.path.insert(0, str(Path.home() / ".openclaw" / "scripts"))
try:
    from vault import load_vault
    _vault = load_vault(os.environ.get("OPENCLAW_VAULT_PASS"))
except Exception:
    _vault = {}

XAI_API_KEY = os.environ.get("XAI_API_KEY", "")  # kept for image gen only
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
CEREBRAS_API_KEY = os.environ.get("CEREBRAS_API_KEY", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")  # HOMIIEE — owner notifications only
TELEGRAM_CHANNEL_BOT_TOKEN = os.environ.get("TELEGRAM_BUSINESS_BOT_TOKEN", "")  # Business bot — channel posts
TELEGRAM_OWNER_ID = "8711428786"
TELEGRAM_CHANNEL_ID = "-1003858597272"

# Reddit (from vault)
REDDIT_CLIENT_ID = _vault.get("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = _vault.get("REDDIT_CLIENT_SECRET", "")
REDDIT_USERNAME = _vault.get("REDDIT_USERNAME", "")
REDDIT_PASSWORD = _vault.get("REDDIT_PASSWORD", "")

# Twitter/X (from vault)
TWITTER_CONSUMER_KEY = _vault.get("TWITTER_CONSUMER_KEY", "")
TWITTER_CONSUMER_SECRET = _vault.get("TWITTER_CONSUMER_SECRET", "")
TWITTER_ACCESS_TOKEN = _vault.get("TWITTER_ACCESS_TOKEN", "")
TWITTER_ACCESS_TOKEN_SECRET = _vault.get("TWITTER_ACCESS_TOKEN_SECRET", "")

SUBREDDITS = [
    "SideProject", "EntrepreneurRideAlong", "Automate",
    "artificial", "SmallBusiness", "SaaS", "nocode", "ChatGPTCoding",
]

# Content angles — rotated throughout the day to keep feed varied
# Mix: freedom/anti-surveillance + underdog origin + practical value
TWEET_ANGLES = [
    # FREEDOM / ANTI-SURVEILLANCE (Shawn Ryan / JRE audience)
    "freedom angle — your AI, your data, no Big Tech watching. off the grid AI",
    "anti-surveillance — while Google reads your emails, our AI runs on YOUR machine. zero spying",
    "sovereignty — tired of billionaires owning your data? build your own AI. we did it on a plumber's salary",
    "distrust angle — every 'free' AI tool is harvesting your data. ours runs locally, no cloud, no tracking",
    "rebellion — they want you dependent on their platforms. we built our own. a plumber and a laptop, off the grid",
    "Orwell angle — Big Tech knows what you search, what you buy, what you think. our AI knows nothing about you because it's YOURS",
    "independence — no Google, no Amazon, no Microsoft. just open-source tools, a $300 laptop, and a plumber who refused to conform",
    "wake up call — if you're using ChatGPT, OpenAI has every conversation. we built private AI that stays on your machine",
    "freedom fighter — built for anyone fed up with government overreach and corporate surveillance. AI that answers to YOU",
    "off the grid — ran this entire AI operation from home wifi and Kali Linux. no corporate data centers. no backdoors",
    # UNDERDOG / ORIGIN STORY
    "plumber origin story — built 13 AI bots with zero code on an old laptop",
    "underdog angle — from fixing pipes to building private AI. no VC, no degree, no permission needed",
    "relatable struggle — I was a plumber who couldn't spell API. now I run 13 bots that work 24/7",
    "bold claim — a plumber with home wifi built what Silicon Valley charges $50K/month for",
    # PRACTICAL VALUE
    "cost breakdown — $0.02/day to run 13 AI assistants. no subscription to Big Tech required",
    "comparison — $500/mo for a VA vs $9/mo for a private AI assistant that never reports to anyone",
    "specific result — one bot handles 200+ customer actions per week, all running locally",
    "behind the scenes — what my 13 bots actually do every day without phoning home to Google",
    "myth busting — you don't need coding or Big Tech's permission to use AI for your business",
    "challenge — give me 5 minutes and I'll show you AI that doesn't spy on you",
    # MOVEMENT / CALL TO ACTION
    "movement — AI revolution isn't about Silicon Valley. it's about regular people taking control",
    "manifesto — for the ones who don't want to conform. your data, your AI, your rules",
    "rally cry — sick of billionaires winning? build your own AI empire. we proved it can be done for $9/month",
    "us vs them — they spent $100 billion on AI to control you. we spent $0.02/day to free ourselves",
    # PRODUCT-FOCUSED (direct sales angles)
    "direct pitch — AI automation starting at $9/mo. 13 bots running 24/7. Cancel anytime. No contracts.",
    "problem-solution — spending 3 hours/day on repetitive tasks? our AI handles it in seconds for $9/mo",
    "profession-specific — contractors: AI estimates, scheduling, customer follow-up. all automated. $9/mo",
    "profession-specific — realtors: AI listing descriptions, market analysis, lead nurture. $29/mo",
    "profession-specific — freelancers: AI proposals, invoicing, client follow-up. start at $9/mo",
    "cost comparison — agencies charge $5K/mo for AI automation. we charge $29/mo. same result.",
    "social proof stats — 13 AI agents. 1,274+ automated actions/week. $0.02/day running cost. real numbers.",
    "testimonial style — one bot sends 48 crypto alerts/day. another handles all my content. while I sleep.",
    "urgency — beta pricing: $9/mo locks in for life. first 100 users only. after that, prices double.",
    "free taste — DM @sgk1904 on Telegram and try our AI free. no card needed.",
    "bundle value — 5 pre-built AI bots for $79.99. deploy in minutes. no coding. no tech skills.",
    "ROI angle — $9/mo replaces $500/mo virtual assistant. that's 98% savings. do the math.",
]

# Smart CTA rotation — alternate between different links
CTA_LINKS = [
    "https://zombie760.github.io",
    "https://t.me/sgk1904",
    "https://t.me/sgk1904",
    "https://zombie760.github.io/free-guide.html",
]

# Image prompts matched to brand — freedom + rebellion + tech sovereignty
IMAGE_STYLES = [
    "lone figure standing against massive corporate surveillance cameras and data towers, defiant stance, dramatic crimson lighting cutting through dark atmosphere, cinematic rebellion aesthetic",
    "a plumber in work clothes building a glowing AI system on a home workbench, garage workshop setting, warm golden light vs cold blue corporate skyline in background, David vs Goliath",
    "old laptop glowing with crimson AI neural network on a kitchen table, coffee cup and tools nearby, intimate home setting, powerful technology from humble origins",
    "digital shield made of code protecting a person from surveillance eyes and corporate logos, crimson and gold energy barrier, dark cinematic atmosphere",
    "9 autonomous AI bots working in a private underground bunker-style setup, no cloud connections, local servers glowing crimson, off-the-grid tech aesthetic",
    "split screen: left side Big Tech glass towers with surveillance cameras, right side independent home AI setup with warm golden glow, freedom vs control",
    "broken chains around a laptop running open-source AI, shattered corporate logos on the ground, dramatic crimson light, liberation concept",
    "person disconnecting ethernet cables from corporate cloud while their local AI server hums independently, dark moody atmosphere with gold accents",
    "revolution visualization: network of independent AI nodes run by regular people, decentralized mesh, no central hub, crimson connections on dark background, grassroots tech",
    "workbench with open-source tools and a laptop running private AI, American flag in background, independence and self-reliance, warm dramatic lighting",
    "surveillance state imagery being overridden by private encrypted AI shield, matrix-style code rain in crimson, digital freedom fighter concept",
    "regular person (plumber, mechanic, teacher) holding a glowing orb of AI power, corporate towers crumbling in distance, dawn lighting, new era",
]

# Dedup file — tracks recent tweets to avoid repeats
DEDUP_FILE = Path.home() / ".openclaw" / "logs" / "tweet-history.json"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
AI_PROVIDERS = [
    ("https://api.groq.com/openai/v1/chat/completions", GROQ_API_KEY, "llama-3.3-70b-versatile"),
    ("https://api.cerebras.ai/v1/chat/completions", CEREBRAS_API_KEY, "llama3.1-8b"),
    ("https://models.github.ai/inference/chat/completions", GITHUB_TOKEN, "Llama-3.3-70b-Instruct"),
    ("https://openrouter.ai/api/v1/chat/completions", OPENROUTER_API_KEY, "meta-llama/llama-3.3-70b-instruct:free"),
    ("https://api.x.ai/v1/chat/completions", XAI_API_KEY, "grok-3-mini-latest"),
]

def api_request(url, payload, extra_headers=None):
    """Direct API request (used for images/non-chat)."""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {XAI_API_KEY}",
        "User-Agent": "Bot-Wave-ContentMachine/2.0"
    }
    if extra_headers:
        headers.update(extra_headers)
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=headers)
    resp = urllib.request.urlopen(req, timeout=90)
    return json.loads(resp.read())

def chat_request(messages, temperature=0.9, max_tokens=500):
    """Chat completion with Groq → OpenRouter → xAI failover."""
    for url, key, model in AI_PROVIDERS:
        if not key:
            print(f"  [SKIP] {model}: no API key configured")
            continue
        try:
            payload = json.dumps({
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }).encode()
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}",
                "User-Agent": "Bot-Wave-ContentMachine/2.0"
            }
            req = urllib.request.Request(url, data=payload, headers=headers)
            resp = json.loads(urllib.request.urlopen(req, timeout=90).read())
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
    raise RuntimeError("All AI providers failed")

def notify_telegram(message, chat_id=None, bot_token=None):
    token = bot_token or TELEGRAM_BOT_TOKEN
    if not token:
        return
    target = chat_id or TELEGRAM_OWNER_ID
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = json.dumps({"chat_id": target, "text": message[:4096],
                       "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(url, data=data,
                                headers={"Content-Type": "application/json",
                                         "User-Agent": "Bot-Wave/2.0"})
    try:
        urllib.request.urlopen(req, timeout=15)
    except Exception as e:
        print(f"[WARN] Telegram notify failed: {e}")

def send_telegram_photo(chat_id, photo_url, caption="", bot_token=None):
    token = bot_token or TELEGRAM_BOT_TOKEN
    if not token:
        return
    # Download image first (xAI URLs are temporary)
    try:
        img_req = urllib.request.Request(photo_url, headers={"User-Agent": "Bot-Wave/2.0"})
        img_data = urllib.request.urlopen(img_req, timeout=30).read()
    except Exception as e:
        print(f"[WARN] Image download failed: {e}, sending text only")
        notify_telegram(caption, chat_id=chat_id, bot_token=token)
        return

    # Multipart upload
    import uuid
    boundary = uuid.uuid4().hex
    url = f"https://api.telegram.org/bot{token}/sendPhoto"

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="caption"\r\n\r\n{caption[:1024]}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="photo"; filename="image.png"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode() + img_data + f"\r\n--{boundary}--\r\n".encode()

    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": "Bot-Wave/2.0"
    })
    try:
        urllib.request.urlopen(req, timeout=30)
    except Exception as e:
        print(f"[WARN] Telegram photo upload failed: {e}")
        notify_telegram(caption, chat_id=chat_id, bot_token=token)

def load_tweet_history():
    if DEDUP_FILE.exists():
        try:
            return json.loads(DEDUP_FILE.read_text())
        except:
            pass
    return []

def save_tweet_history(history):
    DEDUP_FILE.parent.mkdir(exist_ok=True)
    # Keep last 200 entries
    DEDUP_FILE.write_text(json.dumps(history[-200:], indent=2))

def tweet_hash(text):
    return hashlib.md5(text.encode()).hexdigest()[:12]

# ---------------------------------------------------------------------------
# AI content generation — single tweet mode (for 45-min cron)
# ---------------------------------------------------------------------------
def generate_single_tweet():
    now = datetime.now()
    hour = now.hour
    # Pick angle based on time to ensure variety
    angle_idx = (hour * 60 + now.minute) // 45 % len(TWEET_ANGLES)
    angle = TWEET_ANGLES[angle_idx]

    # Load history to avoid repeats
    history = load_tweet_history()
    recent_hashes = [h.get("hash", "") for h in history[-30:]]

    prompt = f"""You are Bot-Wave's Twitter content engine. Time: {now.strftime('%I:%M %p %A')}.

BRAND: A practitioner with zero coding experience built 13 AI agents in 48 hours. Now running an AI automation platform. 1,274+ automated actions/week. Cost: $0.02/day. 'AI For The Rest of Us.'

PRODUCTS: Starter $9/mo, Professional $29/mo, Enterprise $79/mo. Pre-built AI workflows $19.99-$79.99. AI Masterclass $29.99-$99.99. Setup $149, Custom build $299.

TARGET AUDIENCE: Small business owners, contractors, realtors, freelancers, anyone who wants AI automation without tech headaches.

Website: https://zombie760.github.io
Telegram: https://t.me/sgk1904
Bot: https://t.me/sgk1904

TODAY'S ANGLE: {angle}

Generate a single tweet in JSON format:
{{
  "tweet": "The tweet text. Under 260 chars. Bold, specific, results-driven. Mix styles: product pitch, problem-solution, social proof stats, underdog story, or call to action. Include website or bot link in about 60% of tweets. NEVER use hashtags.",
  "image_prompt": "A vivid image prompt for AI image generation. Professional, modern. Themes: automation, productivity, AI helping real people, business growth, technology empowerment. Clean aesthetic with crimson/gold accents on dark background."
}}

Rules:
- Be bold, specific, and results-driven. Use real numbers.
- Sound like someone who built something real and wants to help others do the same
- Mix between product pitches and genuine value
- Anti-Big Tech, pro-freedom, pro-independence
- The plumber-who-built-his-own-AI angle is your superpower
- NEVER repeat yourself — each tweet must feel fresh
- Return ONLY valid JSON"""

    result = chat_request([{"role": "user", "content": prompt}], temperature=0.95, max_tokens=500)

    raw = result["choices"][0]["message"]["content"].strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()

    content = json.loads(raw)

    # Dedup check
    h = tweet_hash(content["tweet"])
    if h in recent_hashes:
        print("[WARN] Duplicate detected, regenerating with higher temperature...")
        result = chat_request(
            [{"role": "user", "content": prompt + "\n\nIMPORTANT: Generate a COMPLETELY DIFFERENT tweet than your first attempt."}],
            temperature=1.0, max_tokens=500
        )
        raw = result["choices"][0]["message"]["content"].strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        content = json.loads(raw.strip())

    print(f"[OK] Tweet generated ({angle[:40]}...)")
    return content

# ---------------------------------------------------------------------------
# AI content generation — full burst mode (daily)
# ---------------------------------------------------------------------------
def generate_burst_content():
    day_name = datetime.now().strftime("%A")
    today = datetime.now().strftime("%Y-%m-%d")

    prompt = f"""You are the content engine for Bot-Wave. Today is {day_name}, {today}.

BRAND STORY: A plumber built 13 AI agents in 48 hours on a $300 laptop in his garage using only open-source tools. Zero formal tech training. Zero Big Tech dependency. Cost: $0.02/day. 'AI For The Rest of Us' — for people tired of being spied on and lied to by the billionaire elite.

TARGET AUDIENCE: Small business owners, tradespeople, freelancers, veterans, independent thinkers — anyone who wants AI that works for THEM without feeding their data to corporations. People who value privacy, independence, and real results.

PRODUCTS: Starter $9/mo, Professional $29/mo, Enterprise $79/mo. Masterclass $29-$99. Workflows $19-$79.
Website: https://zombie760.github.io
Channel: https://t.me/sgk1904
Bot: https://t.me/sgk1904

Generate ALL of the following in valid JSON format:

{{
  "reddit_title": "Compelling title — mix between plumber story, privacy angle, or results-driven (under 100 chars)",
  "reddit_body": "200-400 word Reddit post. Authentic story — plumber built AI in his garage. Share real numbers (13 agents, $0.02/day, 900+ weekly actions). Hit the privacy and independence nerve when relevant, or lead with practical results. Mention website near end. End with 'Happy to answer questions.' NOT salesy.",
  "reddit_subreddit": "Pick best subreddit: SideProject, EntrepreneurRideAlong, Automate, artificial, SmallBusiness, nocode, privacy, selfhosted",
  "tweet_thread": ["4-5 tweets. Mix of: results/stats, product pitch, privacy angle, plumber story. Hook first tweet hard. Last tweet = website or bot link. Under 260 chars each. No hashtags."],
  "channel_post": "150-300 word Telegram channel post. Mix themes: behind-the-scenes of running 13 bots, product showcase, privacy advantage, genuine value tip. Include CTA to DM @sgk1904 or visit https://zombie760.github.io",
  "channel_image_prompt": "Vivid image. Professional AI automation aesthetic. Dark background, crimson/gold accents. Themes: empowerment, automation, independence, technology serving real people."
}}

Rules:
- Hit the freedom/independence nerve. This is a movement, not a product.
- Never fake stats. Use real numbers.
- Sound like a real person who's done asking permission, not a marketer.
- Return ONLY valid JSON."""

    result = chat_request([{"role": "user", "content": prompt}], temperature=0.85, max_tokens=2500)

    raw = result["choices"][0]["message"]["content"].strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]

    content = json.loads(raw.strip())
    print(f"[OK] Burst content generated for {day_name}")
    return content

# ---------------------------------------------------------------------------
# AI image generation via Grok Aurora
# ---------------------------------------------------------------------------
def generate_image(prompt):
    if not XAI_API_KEY:
        return None

    try:
        result = api_request("https://api.x.ai/v1/images/generations", {
            "model": "grok-imagine-image",
            "prompt": prompt,
            "n": 1,
            "aspect_ratio": "16:9",
            "response_format": "url"
        })

        image_url = result["data"][0]["url"]
        print(f"[OK] Image generated")
        return image_url
    except Exception as e:
        print(f"[WARN] Image generation failed: {e}")
        return None

def download_image(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Bot-Wave/2.0"})
        resp = urllib.request.urlopen(req, timeout=30)
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        tmp.write(resp.read())
        tmp.close()
        return tmp.name
    except Exception as e:
        print(f"[WARN] Image download failed: {e}")
        return None

# ---------------------------------------------------------------------------
# Twitter posting
# ---------------------------------------------------------------------------
def get_twitter_client():
    if not all([TWITTER_CONSUMER_KEY, TWITTER_CONSUMER_SECRET,
                TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET]):
        return None, None
    import tweepy
    client = tweepy.Client(
        consumer_key=TWITTER_CONSUMER_KEY,
        consumer_secret=TWITTER_CONSUMER_SECRET,
        access_token=TWITTER_ACCESS_TOKEN,
        access_token_secret=TWITTER_ACCESS_TOKEN_SECRET,
    )
    # V1.1 API for media upload
    auth = tweepy.OAuth1UserHandler(
        TWITTER_CONSUMER_KEY, TWITTER_CONSUMER_SECRET,
        TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET
    )
    api_v1 = tweepy.API(auth)
    return client, api_v1

def post_tweet_with_image(text, image_path=None):
    client, api_v1 = get_twitter_client()
    if not client:
        print("[SKIP] Twitter not configured")
        return None

    try:
        media_id = None
        if image_path and api_v1:
            try:
                media = api_v1.media_upload(image_path)
                media_id = media.media_id
                print(f"[OK] Image uploaded to Twitter")
            except Exception as e:
                print(f"[WARN] Image upload failed, posting text only: {e}")

        kwargs = {"text": text}
        if media_id:
            kwargs["media_ids"] = [media_id]

        resp = client.create_tweet(**kwargs)
        tweet_id = resp.data["id"]
        print(f"[OK] Tweet posted: {text[:60]}...")
        return {"id": tweet_id, "text": text}
    except Exception as e:
        print(f"[ERROR] Tweet failed: {e}")
        return {"error": str(e)}

def post_thread(tweets):
    client, api_v1 = get_twitter_client()
    if not client:
        return []

    results = []
    prev_id = None
    for i, text in enumerate(tweets):
        try:
            kwargs = {"text": text}
            if prev_id:
                kwargs["in_reply_to_tweet_id"] = prev_id
            resp = client.create_tweet(**kwargs)
            prev_id = resp.data["id"]
            results.append({"type": f"thread_{i}", "id": prev_id, "text": text})
            print(f"[OK] Thread {i+1}/{len(tweets)}")
            time.sleep(2)
        except Exception as e:
            print(f"[ERROR] Thread tweet {i+1} failed: {e}")
            results.append({"error": str(e)})
            break
    return results

# ---------------------------------------------------------------------------
# Reddit posting
# ---------------------------------------------------------------------------
def post_reddit(content):
    if not all([REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USERNAME, REDDIT_PASSWORD]):
        print("[SKIP] Reddit credentials not configured")
        return None
    try:
        import praw
        reddit = praw.Reddit(
            client_id=REDDIT_CLIENT_ID, client_secret=REDDIT_CLIENT_SECRET,
            user_agent=f"Bot-Wave-AutoPoster/2.0 by /u/{REDDIT_USERNAME}",
            username=REDDIT_USERNAME, password=REDDIT_PASSWORD,
        )
        me = reddit.user.me()
        print(f"[OK] Reddit as /u/{me}")
        target_sub = content.get("reddit_subreddit", random.choice(SUBREDDITS)).replace("r/", "").strip()
        submission = reddit.subreddit(target_sub).submit(
            title=content["reddit_title"], selftext=content["reddit_body"]
        )
        print(f"[OK] Reddit: r/{target_sub}: {submission.url}")
        return {"subreddit": target_sub, "url": submission.url, "title": content["reddit_title"]}
    except Exception as e:
        print(f"[ERROR] Reddit: {e}")
        return {"error": str(e)}

# ---------------------------------------------------------------------------
# Telegram channel posting
# ---------------------------------------------------------------------------
def post_to_channel(text, image_url=None):
    """Post to public channel using the business bot token (has admin rights on channel)."""
    token = TELEGRAM_CHANNEL_BOT_TOKEN or TELEGRAM_BOT_TOKEN
    if not token:
        print("[SKIP] Telegram not configured")
        return None
    try:
        if image_url:
            send_telegram_photo(TELEGRAM_CHANNEL_ID, image_url, text, bot_token=token)
            print("[OK] Channel photo + text posted")
        else:
            notify_telegram(text, chat_id=TELEGRAM_CHANNEL_ID, bot_token=token)
            print("[OK] Channel text posted")
        return True
    except Exception as e:
        print(f"[ERROR] Channel post: {e}")
        return None

# ---------------------------------------------------------------------------
# Main modes
# ---------------------------------------------------------------------------
def mode_single_tweet(dry_run=False):
    """Single tweet + image. Designed for every-45-min cron."""
    print(f"--- Single Tweet Mode [{datetime.now().strftime('%H:%M')}] ---")

    content = generate_single_tweet()
    tweet_text = content["tweet"]
    image_prompt = content.get("image_prompt", "")

    # Generate image
    image_url = None
    image_path = None
    if image_prompt:
        image_url = generate_image(image_prompt)
        if image_url:
            image_path = download_image(image_url)

    if dry_run:
        print(f"\n[DRY RUN] Tweet: {tweet_text}")
        print(f"[DRY RUN] Image prompt: {image_prompt}")
        print(f"[DRY RUN] Image URL: {image_url}")
        return

    # Post tweet
    result = post_tweet_with_image(tweet_text, image_path)

    # Update history
    history = load_tweet_history()
    history.append({
        "hash": tweet_hash(tweet_text),
        "text": tweet_text,
        "time": datetime.now().isoformat(),
        "result": result
    })
    save_tweet_history(history)

    # Clean up temp image
    if image_path:
        try:
            os.unlink(image_path)
        except:
            pass

    # Notify owner (only on errors)
    if result and "error" in result:
        notify_telegram(f"Tweet FAILED: {result['error']}")

def mode_burst(dry_run=False):
    """Full burst: thread + channel post + reddit. Daily mode."""
    print(f"--- Burst Mode [{datetime.now().strftime('%H:%M')}] ---")

    content = generate_burst_content()

    if dry_run:
        print("\n[DRY RUN]")
        print(json.dumps(content, indent=2))
        notify_telegram(
            f"Burst DRY RUN:\n"
            f"Thread: {len(content.get('tweet_thread',[]))} tweets\n"
            f"Channel: {len(content.get('channel_post',''))} chars\n"
            f"Reddit: r/{content.get('reddit_subreddit','?')}"
        )
        return

    results = {"twitter": [], "channel": None, "reddit": None}

    # 1. Twitter thread
    thread = content.get("tweet_thread", [])
    if thread:
        results["twitter"] = post_thread(thread)
        time.sleep(3)

    # 2. Telegram channel post with image
    channel_text = content.get("channel_post", "")
    if channel_text:
        channel_img_prompt = content.get("channel_image_prompt", "")
        channel_img = generate_image(channel_img_prompt) if channel_img_prompt else None
        results["channel"] = post_to_channel(channel_text, channel_img)
        time.sleep(2)

    # 3. Reddit
    results["reddit"] = post_reddit(content)

    # Report
    report = [f"BURST report — {datetime.now().strftime('%A %b %d %H:%M')}"]
    tw_ok = [r for r in results["twitter"] if "error" not in r]
    if tw_ok:
        report.append(f"Twitter: {len(tw_ok)} thread tweets")
    if results["channel"]:
        report.append("Channel: posted")
    if results["reddit"] and "error" not in results["reddit"]:
        report.append(f"Reddit: r/{results['reddit']['subreddit']}")
    notify_telegram("\n".join(report))

    # Log
    log_dir = Path.home() / ".openclaw" / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / f"burst-{datetime.now().strftime('%Y-%m-%d')}.json"
    log_file.write_text(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "content": content,
        "results": {k: v for k, v in results.items() if v}
    }, indent=2))

def mode_channel(dry_run=False):
    """Telegram channel post only."""
    print(f"--- Channel Mode [{datetime.now().strftime('%H:%M')}] ---")

    content = generate_burst_content()
    channel_text = content.get("channel_post", "")
    channel_img_prompt = content.get("channel_image_prompt", "")

    if dry_run:
        print(f"\n[DRY RUN] Channel: {channel_text}")
        print(f"[DRY RUN] Image: {channel_img_prompt}")
        return

    channel_img = generate_image(channel_img_prompt) if channel_img_prompt else None
    post_to_channel(channel_text, channel_img)

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Bot-Wave Content Machine")
    parser.add_argument("--burst", action="store_true", help="Full burst: thread + channel + reddit")
    parser.add_argument("--channel", action="store_true", help="Telegram channel post only")
    parser.add_argument("--reddit", action="store_true", help="Reddit only")
    parser.add_argument("--twitter", action="store_true", help="Legacy: single tweet mode")
    parser.add_argument("--dry-run", action="store_true", help="Preview mode")
    args = parser.parse_args()

    print(f"=== Bot-Wave Content Machine — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===")

    if args.burst:
        mode_burst(args.dry_run)
    elif args.channel:
        mode_channel(args.dry_run)
    elif args.reddit:
        content = generate_burst_content()
        if args.dry_run:
            print(json.dumps({"reddit": content.get("reddit_title")}, indent=2))
        else:
            post_reddit(content)
    else:
        # Default: single tweet + image (45-min cron mode)
        mode_single_tweet(args.dry_run)


if __name__ == "__main__":
    main()
