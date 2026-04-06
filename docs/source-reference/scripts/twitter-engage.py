#!/usr/bin/env python3
"""
Bot-Wave Twitter Auto-Engager — grows followers on autopilot.
- Auto-follows back anyone who follows you
- Auto-likes tweets that mention you or reply to you
- Auto-replies to mentions with helpful responses
- Searches for relevant conversations and engages

Runs every 30 min via cron.

NOTE: Twitter Free tier only supports tweet posting + reading own timeline.
Search, engagement, and follower endpoints require Basic tier ($100/mo).
This script will gracefully handle 401/403 errors on restricted endpoints.
When revenue supports it, upgrade to Basic tier to unlock full engagement.

Reports to owner via @Deth1_bot (HOMIIEE personal bot).
"""

import os
import sys
import json
import time
import random
import urllib.request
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

# Load Twitter keys from encrypted vault (never from .env)
sys.path.insert(0, str(Path.home() / ".openclaw" / "scripts"))
try:
    from vault import load_vault
    _vault = load_vault(os.environ.get("OPENCLAW_VAULT_PASS"))
except Exception:
    _vault = {}

XAI_API_KEY = os.environ.get("XAI_API_KEY", "")  # kept for fallback
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
CEREBRAS_API_KEY = os.environ.get("CEREBRAS_API_KEY", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
TWITTER_CONSUMER_KEY = _vault.get("TWITTER_CONSUMER_KEY", "")
TWITTER_CONSUMER_SECRET = _vault.get("TWITTER_CONSUMER_SECRET", "")
TWITTER_ACCESS_TOKEN = _vault.get("TWITTER_ACCESS_TOKEN", "")
TWITTER_ACCESS_TOKEN_SECRET = _vault.get("TWITTER_ACCESS_TOKEN_SECRET", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")  # HOMIIEE — owner notifications only
TELEGRAM_OWNER_ID = "8711428786"

STATE_FILE = Path.home() / ".openclaw" / "logs" / "engage-state.json"

def load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except:
            pass
    return {"followed": [], "liked": [], "replied": [], "last_mention_id": None, "last_follower_check": None}

def save_state(state):
    STATE_FILE.parent.mkdir(exist_ok=True)
    # Keep lists trimmed
    for key in ["followed", "liked", "replied"]:
        if key in state:
            state[key] = state[key][-500:]
    STATE_FILE.write_text(json.dumps(state, indent=2))

def notify(msg):
    if not TELEGRAM_BOT_TOKEN:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = json.dumps({"chat_id": TELEGRAM_OWNER_ID, "text": msg[:4096]}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "Bot-Wave/2.0"})
    try:
        urllib.request.urlopen(req, timeout=15)
    except:
        pass

AI_PROVIDERS = [
    ("https://api.groq.com/openai/v1/chat/completions", GROQ_API_KEY, "llama-3.3-70b-versatile"),
    ("https://api.cerebras.ai/v1/chat/completions", CEREBRAS_API_KEY, "llama3.1-8b"),
    ("https://models.github.ai/inference/chat/completions", GITHUB_TOKEN, "Llama-3.3-70b-Instruct"),
    ("https://openrouter.ai/api/v1/chat/completions", OPENROUTER_API_KEY, "meta-llama/llama-3.3-70b-instruct:free"),
    ("https://api.x.ai/v1/chat/completions", XAI_API_KEY, "grok-3-mini-latest"),
]

def generate_reply(their_tweet):
    """Use AI to generate a contextual, helpful reply with failover."""
    if not (GROQ_API_KEY or OPENROUTER_API_KEY or XAI_API_KEY):
        return None

    prompt = f"""You are Bot-Wave, a plumber who built 13 AI bots with zero coding. Someone tweeted at you or about AI automation.

Their tweet: "{their_tweet}"

Write a short, friendly reply (under 240 chars). Be helpful and genuine. If relevant, mention your experience building AI bots. Don't be salesy. Don't use hashtags. Sound human. Return ONLY the reply text, nothing else."""

    for url, key, model in AI_PROVIDERS:
        if not key:
            print(f"  [SKIP] {model}: no API key configured")
            continue
        try:
            payload = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.8, "max_tokens": 100}).encode()
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}", "User-Agent": "Bot-Wave/2.0"})
            resp = json.loads(urllib.request.urlopen(req, timeout=30).read())
            reply = resp["choices"][0]["message"]["content"].strip().strip('"')
            print(f"  [OK] {model} succeeded")
            return reply[:260]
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
    print("[WARN] All AI providers failed for reply generation")
    return None

def main():
    if not all([TWITTER_CONSUMER_KEY, TWITTER_CONSUMER_SECRET,
                TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET]):
        print("[ERROR] Twitter credentials not configured")
        sys.exit(1)

    import tweepy

    client = tweepy.Client(
        consumer_key=TWITTER_CONSUMER_KEY,
        consumer_secret=TWITTER_CONSUMER_SECRET,
        access_token=TWITTER_ACCESS_TOKEN,
        access_token_secret=TWITTER_ACCESS_TOKEN_SECRET,
        wait_on_rate_limit=True
    )

    state = load_state()
    actions = []

    print(f"=== Bot-Wave Auto-Engager — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===")

    # 1. Get my user ID
    try:
        me = client.get_me()
        my_id = me.data.id
        my_username = me.data.username
        print(f"[OK] Authenticated as @{my_username} (ID: {my_id})")
    except Exception as e:
        print(f"[ERROR] Auth failed: {e}")
        sys.exit(1)

    # 2. Auto-follow back (requires Basic tier — gracefully skip on 401/403)
    print("\n[FOLLOWERS] Checking for new followers...")
    try:
        followers = client.get_users_followers(my_id, max_results=50)
        if followers.data:
            following_resp = client.get_users_following(my_id, max_results=200)
            following_ids = set()
            if following_resp.data:
                following_ids = {u.id for u in following_resp.data}

            new_follows = 0
            for follower in followers.data:
                if follower.id not in following_ids and str(follower.id) not in state["followed"]:
                    try:
                        client.follow_user(follower.id)
                        state["followed"].append(str(follower.id))
                        new_follows += 1
                        print(f"  [OK] Followed back @{follower.username}")
                        time.sleep(random.uniform(1, 3))
                        if new_follows >= 15:  # Rate limit safety
                            break
                    except Exception as e:
                        print(f"  [WARN] Follow failed @{follower.username}: {e}")

            if new_follows:
                actions.append(f"Followed back {new_follows} users")
                print(f"[OK] Followed back {new_follows} new followers")
            else:
                print("[OK] No new followers to follow back")
    except Exception as e:
        if "401" in str(e) or "403" in str(e):
            print("[SKIP] Follower endpoint requires Basic tier ($100/mo) — skipping")
        else:
            print(f"[WARN] Follower check failed: {e}")

    # 3. Check mentions and auto-like + reply (requires Basic tier for search)
    print("\n[MENTIONS] Checking mentions...")
    try:
        kwargs = {"max_results": 20}
        if state.get("last_mention_id"):
            kwargs["since_id"] = state["last_mention_id"]

        mentions = client.get_users_mentions(my_id, **kwargs)
        if mentions.data:
            new_likes = 0
            new_replies = 0
            for mention in mentions.data:
                tweet_id = str(mention.id)

                # Update last seen
                if not state.get("last_mention_id") or int(tweet_id) > int(state["last_mention_id"]):
                    state["last_mention_id"] = tweet_id

                # Auto-like
                if tweet_id not in state["liked"]:
                    try:
                        client.like(mention.id)
                        state["liked"].append(tweet_id)
                        new_likes += 1
                        print(f"  [OK] Liked mention: {mention.text[:50]}...")
                    except:
                        pass

                # Auto-reply (limit to 5 per run to avoid spam)
                if tweet_id not in state["replied"] and new_replies < 5:
                    reply_text = generate_reply(mention.text)
                    if reply_text:
                        try:
                            client.create_tweet(text=reply_text, in_reply_to_tweet_id=mention.id)
                            state["replied"].append(tweet_id)
                            new_replies += 1
                            print(f"  [OK] Replied: {reply_text[:50]}...")
                            time.sleep(random.uniform(3, 8))
                        except Exception as e:
                            print(f"  [WARN] Reply failed: {e}")

            if new_likes:
                actions.append(f"Liked {new_likes} mentions")
            if new_replies:
                actions.append(f"Replied to {new_replies} mentions")
        else:
            print("[OK] No new mentions")
    except Exception as e:
        if "401" in str(e) or "403" in str(e):
            print("[SKIP] Mentions endpoint requires Basic tier ($100/mo) — skipping")
        else:
            print(f"[WARN] Mentions check failed: {e}")

    # 4. Search for relevant conversations and like/engage (requires Basic tier)
    print("\n[SEARCH] Finding relevant conversations...")
    search_queries = [
        "AI automation small business",
        "no code AI bot",
        "AI assistant cheap",
        "automate business tasks AI",
        "built AI bot no coding",
    ]
    query = random.choice(search_queries)
    try:
        results = client.search_recent_tweets(
            query=f"{query} -is:retweet lang:en",
            max_results=10
        )
        if results.data:
            search_likes = 0
            for tweet in results.data:
                tid = str(tweet.id)
                if tid not in state["liked"]:
                    try:
                        client.like(tweet.id)
                        state["liked"].append(tid)
                        search_likes += 1
                        print(f"  [OK] Liked: {tweet.text[:50]}...")
                        time.sleep(random.uniform(1, 3))
                        if search_likes >= 10:
                            break
                    except:
                        pass
            if search_likes:
                actions.append(f"Liked {search_likes} relevant tweets ('{query}')")
    except Exception as e:
        if "401" in str(e) or "403" in str(e):
            print("[SKIP] Search endpoint requires Basic tier ($100/mo) — skipping")
        else:
            print(f"[WARN] Search failed: {e}")

    # Save state
    save_state(state)

    # Report
    if actions:
        report = f"Engager report — {datetime.now().strftime('%H:%M')}:\n" + "\n".join(f"• {a}" for a in actions)
        print(f"\n{report}")
        # Only notify owner for significant engagement
        if len(actions) >= 2:
            notify(report)
    else:
        print("\n[OK] No engagement actions this run")

if __name__ == "__main__":
    main()
