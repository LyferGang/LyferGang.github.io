#!/usr/bin/env python3
"""
Bot-Wave Blog Generator — AI-generated SEO blog posts with images,
auto-deployed to GitHub Pages, cross-posted to Twitter + Telegram.

Usage:
    python3 blog-generator.py                  # Generate + publish + promote
    python3 blog-generator.py --dry-run        # Generate content, preview only
    python3 blog-generator.py --topic "..."    # Force a specific topic
    python3 blog-generator.py --no-social      # Publish but skip social posts
    python3 blog-generator.py --index-only     # Rebuild blog index from existing posts
"""

import os
import sys
import json
import re
import time
import random
import argparse
import hashlib
import subprocess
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
                ci = val.find("  #")
                if ci > 0:
                    val = val[:ci].strip()
            if val:
                os.environ[key] = val


load_env()

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
XAI_API_KEY = os.environ.get("XAI_API_KEY", "")  # kept for image gen fallback
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
CEREBRAS_API_KEY = os.environ.get("CEREBRAS_API_KEY", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BUSINESS_BOT_TOKEN", "")
TELEGRAM_OWNER_ID = "8711428786"
TELEGRAM_CHANNEL_ID = "-1003858597272"

AI_PROVIDERS = [
    ("https://api.groq.com/openai/v1/chat/completions", GROQ_API_KEY, "llama-3.3-70b-versatile"),
    ("https://api.cerebras.ai/v1/chat/completions", CEREBRAS_API_KEY, "llama3.1-8b"),
    ("https://models.github.ai/inference/chat/completions", GITHUB_TOKEN, "Llama-3.3-70b-Instruct"),
    ("https://openrouter.ai/api/v1/chat/completions", OPENROUTER_API_KEY, "meta-llama/llama-3.3-70b-instruct:free"),
    ("https://api.x.ai/v1/chat/completions", XAI_API_KEY, "grok-3-mini-latest"),
]

TWITTER_CONSUMER_KEY = os.environ.get("TWITTER_CONSUMER_KEY", "")
TWITTER_CONSUMER_SECRET = os.environ.get("TWITTER_CONSUMER_SECRET", "")
TWITTER_ACCESS_TOKEN = os.environ.get("TWITTER_ACCESS_TOKEN", "")
TWITTER_ACCESS_TOKEN_SECRET = os.environ.get("TWITTER_ACCESS_TOKEN_SECRET", "")

SITE_DIR = Path("/home/gringo/lyfers-site")
BLOG_DIR = SITE_DIR / "blog"
BLOG_IMG_DIR = BLOG_DIR / "img"
SITE_URL = "https://zombie760.github.io"
LOG_DIR = Path.home() / ".openclaw" / "logs"
HISTORY_FILE = LOG_DIR / "blog-history.json"

# Stripe subscribe link (Builder plan as default CTA)
STRIPE_SUBSCRIBE_URL = "https://buy.stripe.com/9B6aEW2R377E0ubcdYgrS0z"

# ---------------------------------------------------------------------------
# Blog topic rotation
# ---------------------------------------------------------------------------
TOPIC_TEMPLATES = [
    # FREEDOM / PRIVACY / ANTI-SURVEILLANCE (primary SEO targets)
    "How to run AI privately without Big Tech watching — a {audience} guide",
    "ChatGPT is reading your conversations. Here's how to host {use_case} AI locally instead",
    "The complete guide to self-hosted AI for {audience} (no cloud, no surveillance)",
    "Why {audience} are ditching Google AI for private, off-grid alternatives",
    "A plumber built 9 private AI bots on home wifi. Here's exactly how (step by step)",
    "{number} reasons to stop giving your data to Big Tech AI (and what to use instead)",
    "Off-grid AI: how to run {use_case} automation without corporate data centers",
    "Private AI for {industry} — your data stays on YOUR machine",
    "LM Studio setup guide: host your own AI on {platform} (no coding needed)",
    "The $0.02/day private AI system that {benefit} — zero Big Tech involvement",
    # UNDERDOG / ORIGIN / PRACTICAL
    "How a plumber with zero coding built an AI empire for $0.02/day",
    "Self-hosted AI vs ChatGPT: real cost and privacy comparison for {industry}",
    "I replaced my {role} with private AI that doesn't report to anyone",
    "The DIY AI revolution: why {audience} don't need Silicon Valley's permission",
    "{number} private AI tools every {audience} should know about in 2026",
    "From plumber to AI builder: the off-grid AI stack anyone can run at home",
    "Why the Shawn Ryan / JRE crowd is switching to self-hosted AI",
    "How to automate {task} with private AI (your data never leaves your machine)",
]

TASK_FILLS = [
    "customer follow-ups", "invoicing", "social media", "lead generation",
    "email responses", "appointment scheduling", "content creation",
    "market research", "competitor analysis", "daily reporting",
    "bid estimation", "inventory tracking", "bookkeeping tasks",
    "client communications", "proposal writing", "data analysis",
]

INDUSTRY_FILLS = [
    "small businesses", "contractors", "freelancers", "realtors",
    "plumbers", "electricians", "landscapers", "consultants",
    "service businesses", "solopreneurs", "side hustlers",
    "veterans", "first responders", "independent thinkers",
    "privacy-conscious professionals", "self-employed workers",
]

USE_CASE_FILLS = [
    "customer service", "content marketing", "financial tracking",
    "lead nurturing", "project management", "sales automation",
    "daily operations", "competitive intelligence",
    "private document analysis", "secure communications",
    "business intelligence", "off-grid workflow automation",
]

AUDIENCE_FILLS = [
    "small business owners", "contractors", "freelancers",
    "solopreneurs", "tradespeople", "side hustlers",
    "non-technical founders", "busy entrepreneurs",
    "privacy advocates", "independent professionals",
    "freedom-first business owners", "anti-Big-Tech professionals",
]

ROLE_FILLS = [
    "virtual assistant", "social media manager", "bookkeeper",
    "marketing intern", "customer service rep", "content writer",
]

BENEFIT_FILLS = [
    "runs my entire back office", "handles 200+ tasks per week",
    "replaced 3 manual workflows", "generates leads while I sleep",
    "writes all my content automatically", "manages my entire schedule",
    "keeps zero data in the cloud", "runs completely off-grid",
]

PLATFORM_FILLS = [
    "Windows 10/11", "macOS", "Linux", "any operating system",
]

# SEO keywords to target — freedom/privacy/self-hosted focus
SEO_KEYWORDS = [
    "private AI", "self-hosted AI", "off-grid AI", "local AI",
    "AI without surveillance", "no cloud AI", "LM Studio",
    "host AI locally", "private AI assistant", "AI privacy",
    "alternative to ChatGPT", "AI without Big Tech", "sovereign AI",
    "self-hosted AI for business", "run AI offline", "open source AI",
    "AI data privacy", "AI for small business", "DIY AI",
    "blue collar AI", "anti-surveillance AI", "decentralized AI",
]

# Image prompt styles for blog hero images — freedom/rebellion theme
BLOG_IMAGE_STYLES = [
    "Wide cinematic shot: lone figure standing defiantly against massive corporate surveillance towers, digital shield of crimson light protecting them, dark moody atmosphere, gold accents, blog header",
    "Dramatic split composition: left side Big Tech glass towers with surveillance cameras, right side independent home AI setup with warm golden glow, dark contrast, freedom vs control, wide banner",
    "A working-class person in practical clothes building a glowing AI system on a workbench in a garage, warm crimson and gold light emanating from the laptop, rebellion against corporate AI, wide format",
    "Broken chains around an open laptop running private AI, shattered Big Tech logos dissolving on the ground, dramatic crimson lightning, liberation concept, dark background, panoramic blog header",
    "Nine autonomous AI bots working in a private underground bunker-style setup, no cloud connections visible, local servers humming with crimson glow, off-grid tech aesthetic, wide cinematic",
    "Digital privacy shield visualization: encrypted data streams forming a protective dome around a person, corporate surveillance rays deflecting off the shield, crimson and gold, wide format",
    "Old laptop on a kitchen table glowing with powerful AI neural network, coffee cup and work tools nearby, intimate home setting versus corporate skyline in window, David vs Goliath, wide banner",
    "Revolution visualization: network of independent AI nodes run by regular people across a landscape, decentralized mesh with no central hub, crimson connections on dark background, panoramic",
    "Person disconnecting from corporate cloud (cables snapping dramatically) while their local AI server hums independently below, freedom moment, dark cinematic with gold highlights, wide format",
    "American independence concept: technology sovereignty, local AI hardware on a desk with open-source code on screen, warm dramatic lighting, self-reliance and freedom, professional blog header",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def api_request(url, payload, extra_headers=None, timeout=120):
    """Make an authenticated API request (used for image gen)."""
    if not XAI_API_KEY:
        raise RuntimeError("XAI_API_KEY not set. Check ~/.openclaw/.env")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {XAI_API_KEY}",
        "User-Agent": "Bot-Wave-BlogGenerator/1.0",
    }
    if extra_headers:
        headers.update(extra_headers)
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=headers)
    resp = urllib.request.urlopen(req, timeout=timeout)
    return json.loads(resp.read())

def chat_request(messages, temperature=0.85, max_tokens=2500):
    """Chat completion with Groq → OpenRouter → xAI failover."""
    for url, key, model in AI_PROVIDERS:
        if not key:
            print(f"  [SKIP] {model}: no API key configured")
            continue
        try:
            payload = json.dumps({"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}).encode()
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}", "User-Agent": "Bot-Wave-BlogGenerator/1.0"})
            resp = json.loads(urllib.request.urlopen(req, timeout=120).read())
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


def parse_json_response(raw):
    """Extract JSON from an LLM response that may contain markdown fences."""
    raw = raw.strip()
    # Strip markdown code fences
    if raw.startswith("```"):
        first_newline = raw.find("\n")
        if first_newline > 0:
            raw = raw[first_newline + 1:]
        else:
            raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()
    return json.loads(raw)


def slugify(text):
    """Convert text to a URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    text = text.strip("-")
    return text[:80]


def notify_telegram(message, chat_id=None):
    """Send a text message via Telegram Bot API."""
    if not TELEGRAM_BOT_TOKEN:
        print("[SKIP] Telegram not configured")
        return
    target = chat_id or TELEGRAM_OWNER_ID
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": target,
        "text": message[:4096],
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "User-Agent": "Bot-Wave/1.0"},
    )
    try:
        urllib.request.urlopen(req, timeout=15)
    except Exception as e:
        print(f"[WARN] Telegram notify failed: {e}")


def run_git(*args, cwd=None):
    """Run a git command and return stdout."""
    cmd = ["git"] + list(args)
    result = subprocess.run(
        cmd, capture_output=True, text=True, cwd=cwd or str(SITE_DIR)
    )
    if result.returncode != 0:
        print(f"[WARN] git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout.strip()


def load_blog_history():
    """Load the blog post history file."""
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text())
        except Exception:
            pass
    return []


def save_blog_history(history):
    """Save the blog post history file."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(history[-500:], indent=2))


# ---------------------------------------------------------------------------
# Topic selection
# ---------------------------------------------------------------------------
def pick_topic(forced_topic=None):
    """Select a blog topic, avoiding recent repeats."""
    if forced_topic:
        return forced_topic

    history = load_blog_history()
    recent_slugs = {h.get("slug", "") for h in history[-20:]}
    recent_titles = {h.get("title", "").lower() for h in history[-20:]}

    # Try up to 10 times to find a non-duplicate topic
    for _ in range(10):
        template = random.choice(TOPIC_TEMPLATES)
        topic = template.format(
            task=random.choice(TASK_FILLS),
            industry=random.choice(INDUSTRY_FILLS),
            use_case=random.choice(USE_CASE_FILLS),
            audience=random.choice(AUDIENCE_FILLS),
            role=random.choice(ROLE_FILLS),
            benefit=random.choice(BENEFIT_FILLS),
            platform=random.choice(PLATFORM_FILLS),
            hours=random.choice(["5", "10", "15", "20"]),
            number=random.choice(["5", "7", "10", "3"]),
        )
        slug = slugify(topic)
        if slug not in recent_slugs and topic.lower() not in recent_titles:
            return topic

    # Fallback: always return something
    return template.format(
        task=random.choice(TASK_FILLS),
        industry=random.choice(INDUSTRY_FILLS),
        use_case=random.choice(USE_CASE_FILLS),
        audience=random.choice(AUDIENCE_FILLS),
        role=random.choice(ROLE_FILLS),
        benefit=random.choice(BENEFIT_FILLS),
        platform=random.choice(PLATFORM_FILLS),
        hours="10",
        number="5",
    )


# ---------------------------------------------------------------------------
# Blog post generation via Grok
# ---------------------------------------------------------------------------
def generate_blog_post(topic):
    """Use Grok to generate a full SEO blog post in JSON format."""
    target_keywords = random.sample(SEO_KEYWORDS, min(5, len(SEO_KEYWORDS)))
    today = datetime.now().strftime("%B %d, %Y")

    prompt = f"""You are an expert SEO content writer for Bot-Wave — "AI For The Rest of Us. For the ones who don't want to conform."

BRAND STORY: A plumber (Kyle Jimenez) with zero coding experience built 9 PRIVATE AI assistants in 48 hours on an old laptop with home wifi. No Google. No Amazon. No Microsoft. No surveillance. Built on Kali Linux with open-source models. Nothing leaves your machine. Cost: $0.02/day. Now helping regular people run their own private AI — free from Big Tech and government eyes.

CORE MESSAGE: Private AI, off-grid AI, self-hosted AI. Your data is yours. Your conversations are yours. No billionaire, no corporation, no three-letter agency has access. This is for people who are done being watched — the Shawn Ryan Show crowd, the JRE listeners, veterans, tradespeople, independent thinkers who refuse to hand their data to Big Tech.

Website: https://zombie760.github.io
Subscriptions: $9/mo (Rookie), $29/mo (Builder), $79/mo (Boss)

TODAY: {today}
TOPIC: {topic}
TARGET KEYWORDS: {', '.join(target_keywords)}

Write a complete SEO-optimized blog post. Return ONLY valid JSON in this exact format:

{{
  "title": "The SEO-optimized blog post title (60-70 chars, include primary keyword)",
  "meta_description": "Compelling meta description for search results (150-160 chars, include keyword, emphasize privacy/freedom)",
  "meta_keywords": "comma, separated, seo, keywords, 8-12 total, include private AI and self-hosted terms",
  "slug": "url-friendly-slug-from-title",
  "excerpt": "A compelling 2-sentence excerpt for the blog index and social sharing (under 200 chars)",
  "body_html": "The full blog post body as HTML. Requirements below.",
  "social_tweet": "A tweet promoting this post (under 250 chars, include link placeholder {{LINK}}). Bold, anti-Big-Tech, freedom angle. No hashtags.",
  "social_telegram": "A Telegram channel post promoting this blog (200-350 chars, include link placeholder {{LINK}}). Hit the privacy/freedom nerve. Engaging teaser.",
  "image_prompt": "A vivid, specific prompt for generating a blog hero image. Theme: freedom vs surveillance, off-grid AI, rebellion against Big Tech, independence. Cinematic, dark moody aesthetic, crimson and gold accents, wide 16:9 format."
}}

BODY HTML REQUIREMENTS:
- 1200-1800 words, structured with proper HTML headings (h2, h3)
- Use <p> tags for paragraphs, <ul>/<ol> for lists, <strong> and <em> for emphasis
- Include 5-8 subheadings using <h2> or <h3> tags
- Naturally work in the target keywords 3-5 times each
- LEAD WITH THE PRIVACY/FREEDOM ANGLE — why private AI matters, what Big Tech does with your data, how to take back control
- Include specific numbers, data points about surveillance and data harvesting
- Reference the plumber origin story, $0.02/day cost, Kali Linux, off-grid setup
- Write in first person where natural ("I built...", "When I realized Google was...")
- Tone: raw, authentic, working-class guy who figured something out. NOT corporate.
- Sound like someone who's done asking permission, not a marketer
- Include at least one concrete step-by-step section
- Do NOT include <h1> — the template handles that
- Do NOT include any <style> or <script> tags
- Do NOT use markdown — only HTML tags
- End with a strong call to action that ties freedom to taking the next step

IMPORTANT: Return ONLY the JSON object. No markdown fences. No explanations."""

    result = chat_request([{"role": "user", "content": prompt}], temperature=0.8, max_tokens=8000)

    raw = result["choices"][0]["message"]["content"]
    post = parse_json_response(raw)

    # Validate required fields
    required = ["title", "meta_description", "meta_keywords", "slug", "body_html",
                "social_tweet", "social_telegram", "image_prompt", "excerpt"]
    for field in required:
        if field not in post or not post[field]:
            raise ValueError(f"Missing required field in generated post: {field}")

    # Clean the slug
    post["slug"] = slugify(post["slug"])

    print(f"[OK] Blog post generated: {post['title']}")
    return post


# ---------------------------------------------------------------------------
# Image generation
# ---------------------------------------------------------------------------
def generate_blog_image(prompt):
    """Generate a blog hero image via xAI image API."""
    if not XAI_API_KEY:
        print("[SKIP] No XAI_API_KEY, skipping image generation")
        return None

    try:
        result = api_request("https://api.x.ai/v1/images/generations", {
            "model": "grok-imagine-image",
            "prompt": prompt,
            "n": 1,
            "response_format": "url",
        }, timeout=120)

        image_url = result["data"][0]["url"]
        print(f"[OK] Blog image generated")
        return image_url
    except Exception as e:
        print(f"[WARN] Image generation failed: {e}")
        # Fallback: use a style prompt if custom one failed
        try:
            fallback_prompt = random.choice(BLOG_IMAGE_STYLES)
            result = api_request("https://api.x.ai/v1/images/generations", {
                "model": "grok-imagine-image",
                "prompt": fallback_prompt,
                "n": 1,
                "response_format": "url",
            }, timeout=120)
            image_url = result["data"][0]["url"]
            print(f"[OK] Blog image generated (fallback prompt)")
            return image_url
        except Exception as e2:
            print(f"[WARN] Fallback image generation also failed: {e2}")
            return None


def download_blog_image(url, filename):
    """Download an image and save it to the blog images directory."""
    BLOG_IMG_DIR.mkdir(parents=True, exist_ok=True)
    dest = BLOG_IMG_DIR / filename
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Bot-Wave/1.0"})
        resp = urllib.request.urlopen(req, timeout=60)
        dest.write_bytes(resp.read())
        print(f"[OK] Image saved: {dest}")
        return dest
    except Exception as e:
        print(f"[WARN] Image download failed: {e}")
        return None


# ---------------------------------------------------------------------------
# HTML template for blog posts
# ---------------------------------------------------------------------------
def render_blog_post_html(post, image_filename, date_str):
    """Render a complete blog post HTML page matching the site aesthetic."""
    og_image = f"{SITE_URL}/blog/img/{image_filename}" if image_filename else f"{SITE_URL}/img/icon-matrix.png"
    post_url = f"{SITE_URL}/blog/blog-{date_str}-{post['slug']}.html"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{post['title']} | Bot-Wave</title>
  <meta name="description" content="{post['meta_description']}" />
  <meta name="keywords" content="{post['meta_keywords']}" />
  <meta name="author" content="Bot-Wave" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{post_url}" />

  <!-- Open Graph -->
  <meta property="og:title" content="{post['title']}" />
  <meta property="og:description" content="{post['meta_description']}" />
  <meta property="og:image" content="{og_image}" />
  <meta property="og:url" content="{post_url}" />
  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="Bot-Wave — AI For The Rest of Us" />
  <meta property="article:published_time" content="{date_str}" />

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:site" content="@lyfer1904" />
  <meta name="twitter:title" content="{post['title']}" />
  <meta name="twitter:description" content="{post['meta_description']}" />
  <meta name="twitter:image" content="{og_image}" />

  <link rel="icon" type="image/png" href="../img/icon-matrix.png" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;500;600;700;800;900&family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet" />
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{
      --black: #080808; --black2: #0c0c0c; --black3: #111111;
      --card: #0e0e0e; --card-hover: #141414;
      --border: #1a1111; --border-bright: rgba(220,20,60,0.2);
      --crimson: #dc143c; --crimson-dim: #a01030; --crimson-bright: #ff1a4a; --crimson-glow: rgba(220,20,60,0.15);
      --gold: #d4af37; --gold-dim: #b8962e; --gold-glow: rgba(212,175,55,0.15);
      --bone: #e8dcc8; --muted: #8a7a6a; --ghost: #3a2a2a; --radius: 3px;
    }}
    html {{ scroll-behavior: smooth; }}
    body {{ font-family: 'Inter', sans-serif; background: var(--black); color: var(--bone); line-height: 1.6; overflow-x: hidden; }}
    ::-webkit-scrollbar {{ width: 6px; }}
    ::-webkit-scrollbar-track {{ background: var(--black); }}
    ::-webkit-scrollbar-thumb {{ background: var(--crimson-dim); border-radius: 3px; }}
    a {{ color: var(--gold); }}
    a:hover {{ color: var(--crimson); }}

    .embers {{ position: fixed; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 0; overflow: hidden; }}
    .ember {{ position: absolute; width: 2px; height: 2px; background: var(--crimson); border-radius: 50%; opacity: 0; animation: emberFloat linear infinite; box-shadow: 0 0 6px var(--crimson), 0 0 12px rgba(220,20,60,0.3); }}
    @keyframes emberFloat {{ 0% {{ transform: translateY(100vh) translateX(0); opacity: 0; }} 10% {{ opacity: 0.8; }} 90% {{ opacity: 0.3; }} 100% {{ transform: translateY(-20vh) translateX(30px); opacity: 0; }} }}
    .scanlines::after {{ content: ''; position: fixed; inset: 0; background: repeating-linear-gradient(0deg, transparent, transparent 3px, rgba(0,0,0,0.015) 3px, rgba(0,0,0,0.015) 6px); pointer-events: none; z-index: 9999; }}
    .divider {{ text-align: center; padding: 1.5rem 0; color: var(--crimson-dim); font-family: 'Cinzel', serif; font-size: 0.7rem; letter-spacing: 0.8rem; opacity: 0.4; }}

    /* NAV */
    .topbar {{ position: sticky; top: 0; z-index: 100; display: flex; align-items: center; justify-content: space-between; padding: 0.7rem 2rem; background: rgba(8,8,8,0.95); backdrop-filter: blur(16px); border-bottom: 1px solid var(--border); }}
    .brand {{ font-family: 'Cinzel', serif; font-size: 1.2rem; font-weight: 900; color: var(--gold); text-decoration: none; letter-spacing: 4px; text-shadow: 0 0 20px var(--gold-glow); }}
    .nav-right {{ display: flex; gap: 1.5rem; align-items: center; }}
    .nav-right a {{ color: var(--muted); text-decoration: none; font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 1px; transition: all 0.3s; }}
    .nav-right a:hover {{ color: var(--crimson); }}

    /* ARTICLE */
    .blog-hero {{ position: relative; width: 100%; max-height: 420px; overflow: hidden; }}
    .blog-hero img {{ width: 100%; height: 420px; object-fit: cover; display: block; filter: brightness(0.7); }}
    .blog-hero-overlay {{ position: absolute; inset: 0; background: linear-gradient(to top, var(--black) 0%, transparent 60%); }}

    .article-header {{ max-width: 800px; margin: -3rem auto 0; padding: 0 2rem; position: relative; z-index: 2; }}
    .article-header .date {{ font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: var(--crimson); text-transform: uppercase; letter-spacing: 2px; margin-bottom: 0.8rem; }}
    .article-header h1 {{ font-family: 'Cinzel', serif; font-size: clamp(1.8rem, 4vw, 2.8rem); font-weight: 900; color: var(--bone); letter-spacing: 2px; line-height: 1.15; margin-bottom: 1rem; }}
    .article-header .excerpt {{ font-size: 1.1rem; color: var(--muted); line-height: 1.7; max-width: 650px; }}

    .article-body {{ max-width: 800px; margin: 2.5rem auto 0; padding: 0 2rem 4rem; position: relative; z-index: 1; }}
    .article-body h2 {{ font-family: 'Cinzel', serif; font-size: clamp(1.3rem, 2.5vw, 1.8rem); font-weight: 800; color: var(--bone); letter-spacing: 2px; margin: 2.5rem 0 1rem; padding-top: 1rem; border-top: 1px solid var(--border); }}
    .article-body h3 {{ font-family: 'Cinzel', serif; font-size: clamp(1rem, 2vw, 1.3rem); font-weight: 700; color: var(--gold); letter-spacing: 1px; margin: 2rem 0 0.8rem; }}
    .article-body p {{ color: var(--bone); font-size: 1rem; line-height: 1.8; margin-bottom: 1.2rem; }}
    .article-body ul, .article-body ol {{ margin: 1rem 0 1.5rem 1.5rem; }}
    .article-body li {{ color: var(--bone); font-size: 0.95rem; line-height: 1.7; margin-bottom: 0.5rem; }}
    .article-body li::marker {{ color: var(--crimson); }}
    .article-body strong {{ color: var(--gold); }}
    .article-body em {{ color: var(--crimson); font-style: italic; }}
    .article-body blockquote {{ border-left: 3px solid var(--crimson); padding: 1rem 1.5rem; margin: 1.5rem 0; background: var(--card); border-radius: 0 var(--radius) var(--radius) 0; }}
    .article-body blockquote p {{ color: var(--muted); font-style: italic; margin-bottom: 0; }}
    .article-body code {{ font-family: 'JetBrains Mono', monospace; font-size: 0.85rem; background: var(--card); border: 1px solid var(--border); padding: 0.15rem 0.4rem; border-radius: 2px; color: var(--crimson); }}

    /* CTA BOXES */
    .cta-box {{ background: var(--card); border: 1px solid var(--crimson); border-radius: var(--radius); padding: 2.5rem 2rem; text-align: center; margin: 2.5rem 0; box-shadow: 0 0 40px var(--crimson-glow); }}
    .cta-box h3 {{ font-family: 'Cinzel', serif; font-size: 1.5rem; font-weight: 900; color: var(--bone); letter-spacing: 2px; margin-bottom: 0.5rem; }}
    .cta-box h3 span {{ color: var(--crimson); }}
    .cta-box p {{ color: var(--muted); max-width: 500px; margin: 0 auto 1.5rem; font-size: 0.95rem; }}
    .cta-btns {{ display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap; }}
    .btn-blood {{ display: inline-block; padding: 0.9rem 2.2rem; background: var(--crimson); color: #fff; font-family: 'Cinzel', serif; font-weight: 800; text-decoration: none; border-radius: 2px; text-transform: uppercase; letter-spacing: 3px; font-size: 0.8rem; transition: all 0.3s; position: relative; overflow: hidden; }}
    .btn-blood::before {{ content: ''; position: absolute; top: 0; left: -100%; width: 100%; height: 100%; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent); transition: left 0.5s; }}
    .btn-blood:hover::before {{ left: 100%; }}
    .btn-blood:hover {{ background: var(--crimson-bright); box-shadow: 0 0 30px var(--crimson-glow); transform: translateY(-2px); color: #fff; }}
    .btn-bone {{ display: inline-block; padding: 0.85rem 2rem; background: transparent; color: var(--gold); font-family: 'Cinzel', serif; font-weight: 600; text-decoration: none; border-radius: 2px; text-transform: uppercase; letter-spacing: 2px; font-size: 0.75rem; border: 1px solid var(--gold-dim); transition: all 0.3s; }}
    .btn-bone:hover {{ background: rgba(212,175,55,0.08); border-color: var(--gold); box-shadow: 0 0 20px var(--gold-glow); }}

    /* AUTHOR */
    .author-box {{ display: flex; align-items: center; gap: 1.2rem; padding: 1.5rem; background: var(--card); border: 1px solid var(--border); border-radius: var(--radius); margin: 2rem 0; }}
    .author-avatar {{ width: 56px; height: 56px; border-radius: 50%; border: 2px solid var(--crimson-dim); background: var(--black3); display: flex; align-items: center; justify-content: center; font-family: 'Cinzel', serif; font-weight: 900; color: var(--gold); font-size: 1.2rem; flex-shrink: 0; }}
    .author-info h4 {{ font-family: 'Cinzel', serif; color: var(--gold); font-size: 0.9rem; letter-spacing: 1px; }}
    .author-info p {{ color: var(--muted); font-size: 0.8rem; line-height: 1.5; margin: 0; }}

    /* FOOTER */
    footer {{ text-align: center; padding: 3rem 2rem; border-top: 1px solid var(--border); background: var(--black2); position: relative; z-index: 1; }}
    .footer-brand {{ font-family: 'Cinzel', serif; font-size: 1.2rem; font-weight: 900; color: var(--gold); letter-spacing: 4px; margin-bottom: 0.8rem; }}
    .footer-links {{ display: flex; justify-content: center; gap: 1.5rem; flex-wrap: wrap; margin-bottom: 1rem; }}
    .footer-links a {{ color: var(--muted); text-decoration: none; font-size: 0.8rem; transition: color 0.3s; }}
    .footer-links a:hover {{ color: var(--crimson); }}
    .footer-copy {{ color: var(--ghost); font-size: 0.7rem; }}

    @media (max-width: 640px) {{
      .topbar {{ padding: 0.6rem 1rem; }}
      .article-header {{ padding: 0 1.5rem; }}
      .article-body {{ padding: 0 1.5rem 3rem; }}
      .blog-hero img {{ height: 220px; }}
      .article-header {{ margin-top: -1.5rem; }}
      .cta-btns {{ flex-direction: column; align-items: center; }}
      .btn-blood, .btn-bone {{ width: 100%; text-align: center; }}
      .author-box {{ flex-direction: column; text-align: center; }}
      .nav-right {{ gap: 0.8rem; }}
    }}
  </style>

  <!-- JSON-LD Structured Data -->
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "BlogPosting",
    "headline": "{post['title']}",
    "description": "{post['meta_description']}",
    "image": "{og_image}",
    "author": {{
      "@type": "Person",
      "name": "Bot-Wave",
      "url": "{SITE_URL}"
    }},
    "publisher": {{
      "@type": "Organization",
      "name": "Bot-Wave",
      "logo": {{
        "@type": "ImageObject",
        "url": "{SITE_URL}/img/icon-matrix.png"
      }}
    }},
    "datePublished": "{date_str}",
    "dateModified": "{date_str}",
    "mainEntityOfPage": {{
      "@type": "WebPage",
      "@id": "{post_url}"
    }}
  }}
  </script>
</head>
<body class="scanlines">

<div class="embers" id="embers" aria-hidden="true"></div>

<!-- NAV -->
<div class="topbar">
  <a href="../index.html" class="brand">Bot-Wave</a>
  <div class="nav-right">
    <a href="index.html">Blog</a>
    <a href="../index.html">Home</a>
    <a href="../free-guide.html">Free Guide</a>
  </div>
</div>

<!-- HERO IMAGE -->
<div class="blog-hero">
  <img src="img/{image_filename}" alt="{post['title']}" />
  <div class="blog-hero-overlay"></div>
</div>

<!-- ARTICLE HEADER -->
<div class="article-header">
  <div class="date">{datetime.strptime(date_str, "%Y-%m-%d").strftime("%B %d, %Y")} &mdash; Bot-Wave</div>
  <h1>{post['title']}</h1>
  <p class="excerpt">{post['excerpt']}</p>
</div>

<div class="divider">&dagger; &dagger; &dagger;</div>

<!-- ARTICLE BODY -->
<div class="article-body">
  {post['body_html']}

  <!-- MID-ARTICLE CTA -->
  <div class="cta-box">
    <h3>Ready to <span>Build</span>?</h3>
    <p>Get the free blueprint that shows you how to build your first AI assistant in minutes. No coding. No BS.</p>
    <div class="cta-btns">
      <a href="../free-guide.html" class="btn-blood">Get the Free Blueprint</a>
      <a href="{STRIPE_SUBSCRIBE_URL}" class="btn-bone">Subscribe &mdash; from $9/mo</a>
    </div>
  </div>

  <!-- AUTHOR -->
  <div class="author-box">
    <div class="author-avatar">S</div>
    <div class="author-info">
      <h4>Bot-Wave</h4>
      <p>A plumber who built 9 AI assistants in 48 hours with zero coding. Now showing everyone else how. AI For The Rest of Us.</p>
    </div>
  </div>
</div>

<div class="divider">&dagger; &dagger; &dagger;</div>

<!-- BOTTOM CTA -->
<section style="padding:4rem 2rem;text-align:center;background:radial-gradient(ellipse at 50% 50%, rgba(220,20,60,0.05), transparent 70%);position:relative;z-index:1;">
  <h2 style="font-family:'Cinzel',serif;font-size:clamp(1.3rem,3vw,1.8rem);font-weight:900;color:var(--bone);letter-spacing:3px;margin-bottom:0.6rem;">The Tech World Built AI for Themselves.</h2>
  <h2 style="font-family:'Cinzel',serif;font-size:clamp(1.3rem,3vw,1.8rem);font-weight:900;color:var(--crimson);letter-spacing:3px;margin-bottom:1.2rem;">We're Bringing It to Everyone Else.</h2>
  <p style="color:var(--muted);max-width:550px;margin:0 auto 2rem;font-size:0.95rem;">If a plumber with zero coding experience can build 9 AI assistants in 48 hours, what could <strong style="color:var(--bone);">you</strong> build?</p>
  <div style="display:flex;gap:1rem;justify-content:center;flex-wrap:wrap;">
    <a href="https://t.me/sgk1904" target="_blank" class="btn-blood">Try the AI Free</a>
    <a href="https://t.me/sgk1904" target="_blank" class="btn-bone">Join the Community</a>
  </div>
</section>

<!-- FOOTER -->
<footer>
  <div class="footer-brand">Bot-Wave</div>
  <div class="footer-links">
    <a href="https://t.me/sgk1904" target="_blank">Talk to AI</a>
    <a href="https://t.me/sgk1904" target="_blank">Channel</a>
    <a href="https://x.com/lyfer1904" target="_blank">X / Twitter</a>
    <a href="../free-guide.html">Free Guide</a>
    <a href="index.html">Blog</a>
    <a href="../index.html">Home</a>
  </div>
  <p class="footer-copy">Built by a plumber. Powered by AI. No corporate middleman.</p>
  <p class="footer-copy" style="margin-top:0.5rem;">&copy; 2026 Bot-Wave. All rights reserved.</p>
</footer>

<script>
(function() {{
  var c = document.getElementById('embers');
  for (var i = 0; i < 20; i++) {{
    var e = document.createElement('div');
    e.className = 'ember';
    e.style.left = Math.random() * 100 + '%';
    e.style.animationDuration = (8 + Math.random() * 12) + 's';
    e.style.animationDelay = Math.random() * 10 + 's';
    e.style.width = e.style.height = (1 + Math.random() * 2) + 'px';
    c.appendChild(e);
  }}
}})();
</script>

</body>
</html>"""


# ---------------------------------------------------------------------------
# Blog index page generation
# ---------------------------------------------------------------------------
def discover_blog_posts():
    """Scan the blog directory for existing post files and extract metadata."""
    posts = []
    if not BLOG_DIR.exists():
        return posts

    for f in sorted(BLOG_DIR.glob("blog-*.html"), reverse=True):
        content = f.read_text(errors="replace")

        # Extract title from <title> tag
        title_match = re.search(r"<title>(.*?)\s*\|", content)
        title = title_match.group(1).strip() if title_match else f.stem

        # Extract date from filename
        date_match = re.search(r"blog-(\d{4}-\d{2}-\d{2})", f.name)
        date_str = date_match.group(1) if date_match else "2026-01-01"

        # Extract meta description
        desc_match = re.search(r'<meta name="description" content="(.*?)"', content)
        description = desc_match.group(1) if desc_match else ""

        # Extract excerpt
        excerpt_match = re.search(r'<p class="excerpt">(.*?)</p>', content, re.DOTALL)
        excerpt = excerpt_match.group(1).strip() if excerpt_match else description[:200]

        # Extract hero image
        img_match = re.search(r'<img src="img/(.*?)"', content)
        image = img_match.group(1) if img_match else ""

        posts.append({
            "filename": f.name,
            "title": title,
            "date": date_str,
            "description": description,
            "excerpt": excerpt,
            "image": image,
        })

    return posts


def build_blog_index(posts):
    """Generate the blog index page listing all posts."""

    if not posts:
        post_cards_html = """
    <div style="text-align:center;padding:4rem 2rem;">
      <p style="color:var(--muted);font-size:1rem;">No posts yet. Check back soon.</p>
    </div>"""
    else:
        cards = []
        for p in posts:
            try:
                formatted_date = datetime.strptime(p["date"], "%Y-%m-%d").strftime("%B %d, %Y")
            except ValueError:
                formatted_date = p["date"]

            img_html = ""
            if p.get("image"):
                img_html = f"""
        <div class="post-img">
          <img src="img/{p['image']}" alt="{p['title']}" loading="lazy" />
        </div>"""

            cards.append(f"""
      <a href="{p['filename']}" class="post-card">
        {img_html}
        <div class="post-content">
          <div class="post-date">{formatted_date}</div>
          <h3>{p['title']}</h3>
          <p>{p['excerpt']}</p>
          <span class="read-more">Read More &rarr;</span>
        </div>
      </a>""")

        post_cards_html = "\n".join(cards)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Blog — Bot-Wave | AI For The Rest of Us</title>
  <meta name="description" content="AI automation tips, tutorials, and insights from a plumber who built 9 AI bots with zero coding. Small business AI, no-code automation, and more." />
  <meta name="keywords" content="AI blog, small business AI, no-code AI, AI automation tips, AI bots, Bot-Wave, AI for beginners" />
  <meta property="og:title" content="Blog — Bot-Wave" />
  <meta property="og:description" content="AI automation tips and insights from a plumber who built 9 AI bots with zero coding." />
  <meta property="og:url" content="{SITE_URL}/blog/" />
  <meta property="og:type" content="website" />
  <meta name="twitter:card" content="summary" />
  <meta name="twitter:site" content="@lyfer1904" />
  <link rel="canonical" href="{SITE_URL}/blog/" />
  <link rel="icon" type="image/png" href="../img/icon-matrix.png" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;500;600;700;800;900&family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet" />
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{
      --black: #080808; --black2: #0c0c0c; --black3: #111111;
      --card: #0e0e0e; --card-hover: #141414;
      --border: #1a1111; --border-bright: rgba(220,20,60,0.2);
      --crimson: #dc143c; --crimson-dim: #a01030; --crimson-bright: #ff1a4a; --crimson-glow: rgba(220,20,60,0.15);
      --gold: #d4af37; --gold-dim: #b8962e; --gold-glow: rgba(212,175,55,0.15);
      --bone: #e8dcc8; --muted: #8a7a6a; --ghost: #3a2a2a; --radius: 3px;
    }}
    html {{ scroll-behavior: smooth; }}
    body {{ font-family: 'Inter', sans-serif; background: var(--black); color: var(--bone); line-height: 1.6; overflow-x: hidden; }}
    ::-webkit-scrollbar {{ width: 6px; }}
    ::-webkit-scrollbar-track {{ background: var(--black); }}
    ::-webkit-scrollbar-thumb {{ background: var(--crimson-dim); border-radius: 3px; }}
    a {{ color: var(--gold); text-decoration: none; }}
    a:hover {{ color: var(--crimson); }}

    .embers {{ position: fixed; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 0; overflow: hidden; }}
    .ember {{ position: absolute; width: 2px; height: 2px; background: var(--crimson); border-radius: 50%; opacity: 0; animation: emberFloat linear infinite; box-shadow: 0 0 6px var(--crimson), 0 0 12px rgba(220,20,60,0.3); }}
    @keyframes emberFloat {{ 0% {{ transform: translateY(100vh) translateX(0); opacity: 0; }} 10% {{ opacity: 0.8; }} 90% {{ opacity: 0.3; }} 100% {{ transform: translateY(-20vh) translateX(30px); opacity: 0; }} }}
    .scanlines::after {{ content: ''; position: fixed; inset: 0; background: repeating-linear-gradient(0deg, transparent, transparent 3px, rgba(0,0,0,0.015) 3px, rgba(0,0,0,0.015) 6px); pointer-events: none; z-index: 9999; }}
    .divider {{ text-align: center; padding: 1.5rem 0; color: var(--crimson-dim); font-family: 'Cinzel', serif; font-size: 0.7rem; letter-spacing: 0.8rem; opacity: 0.4; }}

    .topbar {{ position: sticky; top: 0; z-index: 100; display: flex; align-items: center; justify-content: space-between; padding: 0.7rem 2rem; background: rgba(8,8,8,0.95); backdrop-filter: blur(16px); border-bottom: 1px solid var(--border); }}
    .brand {{ font-family: 'Cinzel', serif; font-size: 1.2rem; font-weight: 900; color: var(--gold); text-decoration: none; letter-spacing: 4px; text-shadow: 0 0 20px var(--gold-glow); }}
    .nav-right {{ display: flex; gap: 1.5rem; align-items: center; }}
    .nav-right a {{ color: var(--muted); text-decoration: none; font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 1px; transition: all 0.3s; }}
    .nav-right a:hover {{ color: var(--crimson); }}

    .page-header {{ padding: 5rem 2rem 3rem; text-align: center; background: radial-gradient(ellipse at 50% 30%, rgba(220,20,60,0.04), transparent 70%); position: relative; z-index: 1; }}
    .page-header h1 {{ font-family: 'Cinzel', serif; font-size: clamp(2rem, 5vw, 3.5rem); font-weight: 900; color: var(--bone); letter-spacing: 3px; margin-bottom: 0.5rem; }}
    .page-header h1 span {{ color: var(--crimson); }}
    .page-header p {{ color: var(--muted); font-size: 1rem; max-width: 600px; margin: 0 auto; }}

    .blog-grid {{ max-width: 1000px; margin: 0 auto; padding: 2rem; display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 1.5rem; position: relative; z-index: 1; }}

    .post-card {{ display: block; background: var(--card); border: 1px solid var(--border); border-radius: var(--radius); overflow: hidden; transition: all 0.3s; text-decoration: none; }}
    .post-card:hover {{ border-color: var(--crimson-dim); box-shadow: 0 0 30px var(--crimson-glow); transform: translateY(-4px); }}
    .post-img {{ width: 100%; height: 180px; overflow: hidden; }}
    .post-img img {{ width: 100%; height: 100%; object-fit: cover; transition: transform 0.3s; }}
    .post-card:hover .post-img img {{ transform: scale(1.05); }}
    .post-content {{ padding: 1.2rem 1.5rem 1.5rem; }}
    .post-date {{ font-family: 'JetBrains Mono', monospace; font-size: 0.65rem; color: var(--crimson); text-transform: uppercase; letter-spacing: 2px; margin-bottom: 0.5rem; }}
    .post-content h3 {{ font-family: 'Cinzel', serif; font-size: 1rem; font-weight: 800; color: var(--bone); letter-spacing: 1px; margin-bottom: 0.5rem; line-height: 1.3; }}
    .post-content p {{ color: var(--muted); font-size: 0.82rem; line-height: 1.5; margin-bottom: 0.8rem; }}
    .read-more {{ font-family: 'Cinzel', serif; font-size: 0.7rem; font-weight: 700; color: var(--gold); text-transform: uppercase; letter-spacing: 2px; }}
    .post-card:hover .read-more {{ color: var(--crimson); }}

    .btn-blood {{ display: inline-block; padding: 0.9rem 2.2rem; background: var(--crimson); color: #fff; font-family: 'Cinzel', serif; font-weight: 800; text-decoration: none; border-radius: 2px; text-transform: uppercase; letter-spacing: 3px; font-size: 0.8rem; transition: all 0.3s; }}
    .btn-blood:hover {{ background: var(--crimson-bright); box-shadow: 0 0 30px var(--crimson-glow); transform: translateY(-2px); color: #fff; }}

    footer {{ text-align: center; padding: 3rem 2rem; border-top: 1px solid var(--border); background: var(--black2); position: relative; z-index: 1; }}
    .footer-brand {{ font-family: 'Cinzel', serif; font-size: 1.2rem; font-weight: 900; color: var(--gold); letter-spacing: 4px; margin-bottom: 0.8rem; }}
    .footer-links {{ display: flex; justify-content: center; gap: 1.5rem; flex-wrap: wrap; margin-bottom: 1rem; }}
    .footer-links a {{ color: var(--muted); text-decoration: none; font-size: 0.8rem; transition: color 0.3s; }}
    .footer-links a:hover {{ color: var(--crimson); }}
    .footer-copy {{ color: var(--ghost); font-size: 0.7rem; }}

    @media (max-width: 640px) {{
      .topbar {{ padding: 0.6rem 1rem; }}
      .blog-grid {{ grid-template-columns: 1fr; padding: 1.5rem; }}
      .nav-right {{ gap: 0.8rem; }}
    }}
  </style>
</head>
<body class="scanlines">

<div class="embers" id="embers" aria-hidden="true"></div>

<div class="topbar">
  <a href="../index.html" class="brand">Bot-Wave</a>
  <div class="nav-right">
    <a href="../index.html">Home</a>
    <a href="../free-guide.html">Free Guide</a>
    <a href="https://t.me/sgk1904" target="_blank">Try AI</a>
  </div>
</div>

<div class="page-header">
  <h1>The <span>Bot-Wave</span> Blog</h1>
  <p>AI automation tips, tutorials, and real-world insights from a plumber who built 9 AI bots with zero coding experience.</p>
</div>

<div class="divider">&dagger; &dagger; &dagger;</div>

<div class="blog-grid">
  {post_cards_html}
</div>

<div class="divider">&dagger; &dagger; &dagger;</div>

<section style="padding:4rem 2rem;text-align:center;position:relative;z-index:1;">
  <h2 style="font-family:'Cinzel',serif;font-size:1.5rem;font-weight:900;color:var(--bone);letter-spacing:3px;margin-bottom:0.8rem;">Want Your Own AI Assistant?</h2>
  <p style="color:var(--muted);max-width:500px;margin:0 auto 1.5rem;">Start free. No coding. No credit card. Just open Telegram and say hello.</p>
  <a href="https://t.me/sgk1904" target="_blank" class="btn-blood">Try It Free</a>
</section>

<footer>
  <div class="footer-brand">Bot-Wave</div>
  <div class="footer-links">
    <a href="https://t.me/sgk1904" target="_blank">Talk to AI</a>
    <a href="https://t.me/sgk1904" target="_blank">Channel</a>
    <a href="https://x.com/lyfer1904" target="_blank">X / Twitter</a>
    <a href="../free-guide.html">Free Guide</a>
    <a href="../index.html">Home</a>
  </div>
  <p class="footer-copy">Built by a plumber. Powered by AI. No corporate middleman.</p>
  <p class="footer-copy" style="margin-top:0.5rem;">&copy; 2026 Bot-Wave. All rights reserved.</p>
</footer>

<script>
(function() {{
  var c = document.getElementById('embers');
  for (var i = 0; i < 20; i++) {{
    var e = document.createElement('div');
    e.className = 'ember';
    e.style.left = Math.random() * 100 + '%';
    e.style.animationDuration = (8 + Math.random() * 12) + 's';
    e.style.animationDelay = Math.random() * 10 + 's';
    e.style.width = e.style.height = (1 + Math.random() * 2) + 'px';
    c.appendChild(e);
  }}
}})();
</script>

</body>
</html>"""


# ---------------------------------------------------------------------------
# Social posting
# ---------------------------------------------------------------------------
def post_to_twitter(tweet_text, image_path=None):
    """Post the blog announcement to Twitter/X via tweepy."""
    if not all([TWITTER_CONSUMER_KEY, TWITTER_CONSUMER_SECRET,
                TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET]):
        print("[SKIP] Twitter credentials not configured")
        return None

    try:
        import tweepy
    except ImportError:
        print("[SKIP] tweepy not installed (pip install tweepy)")
        return None

    try:
        client = tweepy.Client(
            consumer_key=TWITTER_CONSUMER_KEY,
            consumer_secret=TWITTER_CONSUMER_SECRET,
            access_token=TWITTER_ACCESS_TOKEN,
            access_token_secret=TWITTER_ACCESS_TOKEN_SECRET,
        )

        media_id = None
        if image_path and Path(image_path).exists():
            try:
                auth = tweepy.OAuth1UserHandler(
                    TWITTER_CONSUMER_KEY, TWITTER_CONSUMER_SECRET,
                    TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET,
                )
                api_v1 = tweepy.API(auth)
                media = api_v1.media_upload(str(image_path))
                media_id = media.media_id
                print("[OK] Image uploaded to Twitter")
            except Exception as e:
                print(f"[WARN] Twitter image upload failed: {e}")

        kwargs = {"text": tweet_text}
        if media_id:
            kwargs["media_ids"] = [media_id]

        resp = client.create_tweet(**kwargs)
        tweet_id = resp.data["id"]
        print(f"[OK] Tweet posted: {tweet_text[:60]}...")
        return {"id": tweet_id, "text": tweet_text}
    except Exception as e:
        print(f"[ERROR] Twitter post failed: {e}")
        return {"error": str(e)}


def post_to_telegram_channel(message):
    """Post blog announcement to Telegram channel."""
    if not TELEGRAM_BOT_TOKEN:
        print("[SKIP] Telegram not configured")
        return None

    try:
        notify_telegram(message, chat_id=TELEGRAM_CHANNEL_ID)
        print("[OK] Telegram channel post sent")
        return True
    except Exception as e:
        print(f"[ERROR] Telegram channel post failed: {e}")
        return None


# ---------------------------------------------------------------------------
# Git operations
# ---------------------------------------------------------------------------
def git_add_commit_push(post_filename, image_filename, date_str, title):
    """Stage, commit, and push the new blog post + updated index."""
    files_to_add = [
        f"blog/{post_filename}",
        "blog/index.html",
    ]
    if image_filename:
        files_to_add.append(f"blog/img/{image_filename}")

    for f in files_to_add:
        full_path = SITE_DIR / f
        if full_path.exists():
            run_git("add", f)
            print(f"[OK] git add {f}")
        else:
            print(f"[WARN] File not found for git add: {f}")

    commit_msg = f"blog: {title} ({date_str})"
    result = run_git("commit", "-m", commit_msg)
    if "nothing to commit" in result.lower():
        print("[WARN] Nothing to commit")
        return False

    print(f"[OK] Committed: {commit_msg}")

    push_result = run_git("push")
    if push_result:
        print(f"[OK] Pushed to remote")
    else:
        # push may return empty on success
        print("[OK] Push completed")

    return True


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------
def generate_and_publish(topic=None, dry_run=False, no_social=False):
    """Full pipeline: generate post, image, write files, deploy, promote."""
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")

    print(f"\n{'='*60}")
    print(f"  Bot-Wave Blog Generator")
    print(f"  {now.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Mode: {'DRY RUN' if dry_run else 'LIVE'}")
    print(f"{'='*60}\n")

    # --- Step 1: Pick topic ---
    selected_topic = pick_topic(topic)
    print(f"[1/7] Topic: {selected_topic}")

    # --- Step 2: Generate blog post content ---
    print(f"[2/7] Generating blog post via Grok...")
    post = generate_blog_post(selected_topic)
    print(f"       Title: {post['title']}")
    print(f"       Slug: {post['slug']}")
    print(f"       Excerpt: {post['excerpt'][:100]}...")

    # --- Step 3: Generate hero image ---
    print(f"[3/7] Generating hero image...")
    image_filename = f"blog-{date_str}-{post['slug']}.png"
    image_url = generate_blog_image(post.get("image_prompt", random.choice(BLOG_IMAGE_STYLES)))

    local_image_path = None
    if image_url:
        if not dry_run:
            local_image_path = download_blog_image(image_url, image_filename)
            if not local_image_path:
                image_filename = ""
        else:
            print(f"       [DRY RUN] Would download image to: blog/img/{image_filename}")
            print(f"       Image URL: {image_url}")
    else:
        image_filename = ""
        print("       [WARN] No image generated, proceeding without hero image")

    # Use a fallback image reference if generation failed
    if not image_filename:
        image_filename = ""

    # --- Step 4: Write blog post HTML ---
    post_filename = f"blog-{date_str}-{post['slug']}.html"
    post_filepath = BLOG_DIR / post_filename
    post_url = f"{SITE_URL}/blog/{post_filename}"

    print(f"[4/7] Writing blog post: {post_filename}")

    if dry_run:
        print(f"       [DRY RUN] Would write to: {post_filepath}")
        print(f"       Post URL: {post_url}")
    else:
        BLOG_DIR.mkdir(parents=True, exist_ok=True)
        BLOG_IMG_DIR.mkdir(parents=True, exist_ok=True)

        # If no image was generated, use a fallback in the template
        effective_image = image_filename if image_filename else "../img/icon-matrix.png"
        html_content = render_blog_post_html(post, effective_image, date_str)
        post_filepath.write_text(html_content)
        print(f"       Written: {post_filepath}")

    # --- Step 5: Rebuild blog index ---
    print(f"[5/7] Rebuilding blog index...")
    if dry_run:
        print("       [DRY RUN] Would rebuild blog/index.html")
    else:
        posts = discover_blog_posts()
        index_html = build_blog_index(posts)
        index_path = BLOG_DIR / "index.html"
        index_path.write_text(index_html)
        print(f"       Index updated with {len(posts)} posts")

    # --- Step 6: Git commit + push ---
    print(f"[6/7] Deploying to GitHub Pages...")
    if dry_run:
        print("       [DRY RUN] Would git add, commit, push")
    else:
        deployed = git_add_commit_push(post_filename, image_filename, date_str, post['title'])
        if deployed:
            print(f"       Live at: {post_url}")
        else:
            print("       [WARN] Deployment may have had issues, check git status")

    # --- Step 7: Social promotion ---
    print(f"[7/7] Social promotion...")
    tweet_text = post["social_tweet"].replace("{LINK}", post_url).replace("{{LINK}}", post_url)
    telegram_text = post["social_telegram"].replace("{LINK}", post_url).replace("{{LINK}}", post_url)

    if dry_run:
        print(f"       [DRY RUN] Twitter: {tweet_text}")
        print(f"       [DRY RUN] Telegram: {telegram_text}")
    elif no_social:
        print("       [SKIP] --no-social flag set")
    else:
        # Download image for Twitter upload
        twitter_image = None
        if image_url:
            try:
                req = urllib.request.Request(image_url, headers={"User-Agent": "Bot-Wave/1.0"})
                resp = urllib.request.urlopen(req, timeout=60)
                tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                tmp.write(resp.read())
                tmp.close()
                twitter_image = tmp.name
            except Exception as e:
                print(f"       [WARN] Could not download image for Twitter: {e}")

        # Twitter
        twitter_result = post_to_twitter(tweet_text, twitter_image)
        if twitter_result and "error" not in twitter_result:
            print(f"       Twitter: posted")
        time.sleep(2)

        # Telegram channel
        channel_msg = (
            f"<b>New Blog Post</b>\n\n"
            f"{telegram_text}\n\n"
            f'<a href="{post_url}">Read the full post</a>'
        )
        post_to_telegram_channel(channel_msg)

        # Notify owner
        notify_telegram(
            f"Blog published!\n\n"
            f"Title: {post['title']}\n"
            f"URL: {post_url}\n"
            f"Twitter: {'posted' if twitter_result and 'error' not in (twitter_result or {}) else 'skipped/failed'}\n"
            f"Telegram channel: posted"
        )

        # Clean up temp image
        if twitter_image:
            try:
                os.unlink(twitter_image)
            except Exception:
                pass

    # --- Save to history ---
    history = load_blog_history()
    history.append({
        "date": date_str,
        "title": post["title"],
        "slug": post["slug"],
        "filename": post_filename,
        "url": post_url,
        "topic": selected_topic,
        "dry_run": dry_run,
        "timestamp": now.isoformat(),
    })
    save_blog_history(history)

    # --- Summary ---
    print(f"\n{'='*60}")
    print(f"  {'DRY RUN COMPLETE' if dry_run else 'PUBLISHED'}")
    print(f"  Title: {post['title']}")
    print(f"  URL:   {post_url}")
    print(f"{'='*60}\n")

    return post


def rebuild_index_only():
    """Rebuild the blog index from existing post files without generating new content."""
    print("Rebuilding blog index from existing posts...")
    BLOG_DIR.mkdir(parents=True, exist_ok=True)

    posts = discover_blog_posts()
    if not posts:
        print("[WARN] No blog posts found in blog/ directory")

    index_html = build_blog_index(posts)
    index_path = BLOG_DIR / "index.html"
    index_path.write_text(index_html)
    print(f"[OK] Index rebuilt with {len(posts)} posts: {index_path}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Bot-Wave Blog Generator — AI-generated SEO blog posts"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Generate content and preview without publishing"
    )
    parser.add_argument(
        "--topic", type=str, default=None,
        help="Force a specific blog topic instead of random selection"
    )
    parser.add_argument(
        "--no-social", action="store_true",
        help="Publish the post but skip Twitter/Telegram promotion"
    )
    parser.add_argument(
        "--index-only", action="store_true",
        help="Only rebuild the blog index page from existing posts"
    )
    args = parser.parse_args()

    if args.index_only:
        rebuild_index_only()
        return

    generate_and_publish(
        topic=args.topic,
        dry_run=args.dry_run,
        no_social=args.no_social,
    )


if __name__ == "__main__":
    main()
