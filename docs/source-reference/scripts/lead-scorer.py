#!/usr/bin/env python3
"""
Bot-Wave Lead Scorer — AI-powered lead qualification from Telegram interactions.

Analyzes DM conversations from @sgk1904, scores leads by
engagement level, and flags hot prospects for immediate follow-up.

Scoring factors:
  - Message count (more messages = more interested)
  - Question quality (asking about pricing = high intent)
  - Response time (replying quickly = engaged)
  - Keywords (pricing, subscribe, setup, buy = hot signals)
  - Recency (recent activity weighted higher)

Usage:
    python3 lead-scorer.py                 # Score all leads, report top 10
    python3 lead-scorer.py --hot           # Show hot leads only (score >= 70)
    python3 lead-scorer.py --all           # Full lead database dump
    python3 lead-scorer.py --refresh       # Pull fresh data from Telegram API

Cron (daily 7pm):
    0 19 * * * /usr/bin/python3 /home/gringo/.openclaw/scripts/lead-scorer.py >> /home/gringo/.openclaw/logs/leads.log 2>&1
"""

import os
import sys
import json
import time
import re
import urllib.request
from datetime import datetime, timezone, timedelta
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

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BUSINESS_BOT_TOKEN", "")
TELEGRAM_OWNER_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_OWNER_ID = "8711428786"

LEADS_FILE = Path.home() / ".openclaw" / "logs" / "leads.json"
SCORES_FILE = Path.home() / ".openclaw" / "logs" / "lead-scores.json"

# High-intent keywords and their weights
HOT_KEYWORDS = {
    "price": 15, "pricing": 15, "cost": 15, "how much": 15,
    "subscribe": 20, "subscription": 20, "sign up": 20, "signup": 20,
    "buy": 18, "purchase": 18, "pay": 15, "payment": 15,
    "setup": 12, "install": 12, "deploy": 12, "configure": 12,
    "demo": 10, "trial": 10, "free": 8, "test": 8,
    "business": 10, "company": 10, "agency": 10,
    "bot": 8, "automate": 10, "automation": 10,
    "plumber": 12, "electrician": 12, "contractor": 12, "trades": 12,
    "revenue": 10, "money": 8, "income": 8, "profit": 10,
    "stripe": 15, "checkout": 15,
    "rookie": 12, "builder": 12, "boss": 12,
}

COLD_KEYWORDS = {
    "unsubscribe": -20, "stop": -10, "spam": -15, "scam": -20,
    "no thanks": -10, "not interested": -15,
}


def tg_api(method, token=None, params=None):
    """Call Telegram Bot API."""
    token = token or TELEGRAM_BOT_TOKEN
    if not token:
        return None
    url = f"https://api.telegram.org/bot{token}/{method}"
    if params:
        url += "?" + "&".join(f"{k}={v}" for k, v in params.items())
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Bot-Wave-Leads/1.0"})
        resp = json.loads(urllib.request.urlopen(req, timeout=15).read())
        if resp.get("ok"):
            return resp.get("result")
    except Exception:
        pass
    return None


def notify(msg):
    if not TELEGRAM_OWNER_TOKEN:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_OWNER_TOKEN}/sendMessage"
    data = json.dumps({
        "chat_id": TELEGRAM_OWNER_ID,
        "text": msg[:4096],
        "parse_mode": "HTML"
    }).encode()
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "User-Agent": "Bot-Wave-Leads/1.0"}
    )
    try:
        urllib.request.urlopen(req, timeout=15)
    except Exception:
        pass


def load_leads():
    if LEADS_FILE.exists():
        try:
            return json.loads(LEADS_FILE.read_text())
        except Exception:
            pass
    return {}


def load_scores():
    if SCORES_FILE.exists():
        try:
            return json.loads(SCORES_FILE.read_text())
        except Exception:
            pass
    return {"leads": {}, "last_scored": None}


def save_scores(data):
    SCORES_FILE.parent.mkdir(exist_ok=True)
    SCORES_FILE.write_text(json.dumps(data, indent=2))


def score_lead(lead_data):
    """Score a single lead based on their interaction history."""
    score = 0
    signals = []

    messages = lead_data.get("messages", [])
    if not messages:
        return 0, ["No messages"]

    # 1. Message count (0-20 points)
    msg_count = len(messages)
    if msg_count >= 10:
        score += 20
        signals.append(f"{msg_count} messages (very engaged)")
    elif msg_count >= 5:
        score += 15
        signals.append(f"{msg_count} messages (engaged)")
    elif msg_count >= 3:
        score += 10
        signals.append(f"{msg_count} messages (interested)")
    elif msg_count >= 1:
        score += 5
        signals.append(f"{msg_count} message(s)")

    # 2. Keyword analysis (0-40 points, capped)
    all_text = " ".join(m.get("text", "") for m in messages).lower()
    keyword_score = 0
    hot_found = []
    for kw, weight in HOT_KEYWORDS.items():
        if kw in all_text:
            keyword_score += weight
            hot_found.append(kw)
    for kw, weight in COLD_KEYWORDS.items():
        if kw in all_text:
            keyword_score += weight  # negative
    keyword_score = max(-20, min(40, keyword_score))
    score += keyword_score
    if hot_found:
        signals.append(f"Hot keywords: {', '.join(hot_found[:5])}")

    # 3. Recency (0-20 points)
    last_msg_time = max(
        (m.get("date", 0) for m in messages),
        default=0
    )
    if last_msg_time:
        days_ago = (time.time() - last_msg_time) / 86400
        if days_ago <= 1:
            score += 20
            signals.append("Active today")
        elif days_ago <= 3:
            score += 15
            signals.append("Active this week")
        elif days_ago <= 7:
            score += 10
            signals.append(f"Last seen {int(days_ago)}d ago")
        elif days_ago <= 30:
            score += 5
            signals.append(f"Last seen {int(days_ago)}d ago")
        else:
            signals.append(f"Dormant ({int(days_ago)}d)")

    # 4. Question marks = asking questions = engaged (0-10 points)
    questions = sum(1 for m in messages if "?" in m.get("text", ""))
    if questions >= 3:
        score += 10
        signals.append(f"{questions} questions asked")
    elif questions >= 1:
        score += 5
        signals.append(f"{questions} question(s)")

    # 5. Long messages = high effort = high intent (0-10 points)
    avg_len = sum(len(m.get("text", "")) for m in messages) / max(1, len(messages))
    if avg_len > 100:
        score += 10
        signals.append("Detailed messages")
    elif avg_len > 50:
        score += 5

    return max(0, min(100, score)), signals


def classify_lead(score):
    """Classify lead by score."""
    if score >= 70:
        return "\U0001f525 HOT"
    elif score >= 50:
        return "\U0001f7e1 WARM"
    elif score >= 25:
        return "\U0001f535 COOL"
    else:
        return "\u26aa COLD"


def refresh_from_telegram():
    """Pull recent updates from Telegram to build lead profiles."""
    leads = load_leads()

    # Get recent updates from business bot
    updates = tg_api("getUpdates", params={"limit": "100", "timeout": "1"})
    if not updates:
        print("[WARN] No updates from Telegram (may need offset reset)")
        return leads

    new_leads = 0
    new_messages = 0

    for update in updates:
        msg = update.get("message", {})
        if not msg:
            continue

        chat = msg.get("chat", {})
        if chat.get("type") != "private":
            continue

        user_id = str(chat.get("id", ""))
        if user_id == TELEGRAM_OWNER_ID:
            continue

        # Build lead profile
        if user_id not in leads:
            leads[user_id] = {
                "user_id": user_id,
                "first_name": msg.get("from", {}).get("first_name", ""),
                "username": msg.get("from", {}).get("username", ""),
                "first_seen": msg.get("date", 0),
                "messages": [],
            }
            new_leads += 1

        # Add message
        text = msg.get("text", "")
        if text:
            leads[user_id]["messages"].append({
                "text": text,
                "date": msg.get("date", 0),
                "message_id": msg.get("message_id", 0),
            })
            new_messages += 1
            leads[user_id]["last_seen"] = msg.get("date", 0)

    # Trim message history (keep last 50 per lead)
    for uid in leads:
        if "messages" in leads[uid]:
            leads[uid]["messages"] = leads[uid]["messages"][-50:]

    # Save
    LEADS_FILE.parent.mkdir(exist_ok=True)
    LEADS_FILE.write_text(json.dumps(leads, indent=2))

    print(f"[OK] Refreshed: {new_leads} new leads, {new_messages} new messages")
    return leads


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Bot-Wave Lead Scorer")
    parser.add_argument("--hot", action="store_true", help="Hot leads only")
    parser.add_argument("--all", action="store_true", help="All leads")
    parser.add_argument("--refresh", action="store_true", help="Pull fresh Telegram data")
    parser.add_argument("--silent", action="store_true", help="No Telegram notification")
    args = parser.parse_args()

    print(f"=== Bot-Wave Lead Scorer — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===\n")

    # Refresh data if requested
    if args.refresh:
        print("[REFRESH] Pulling latest Telegram data...")
        leads = refresh_from_telegram()
    else:
        leads = load_leads()

    if not leads:
        print("[INFO] No leads yet. Leads are captured when users DM @sgk1904")
        print("[TIP] Run with --refresh to pull latest Telegram updates")
        return

    # Score all leads
    scored = []
    for user_id, lead_data in leads.items():
        score, signals = score_lead(lead_data)
        name = lead_data.get("first_name", "") or lead_data.get("username", user_id)
        username = lead_data.get("username", "")
        msg_count = len(lead_data.get("messages", []))
        classification = classify_lead(score)

        scored.append({
            "user_id": user_id,
            "name": name,
            "username": username,
            "score": score,
            "classification": classification,
            "signals": signals,
            "msg_count": msg_count,
        })

    # Sort by score
    scored.sort(key=lambda x: x["score"], reverse=True)

    # Filter
    if args.hot:
        scored = [s for s in scored if s["score"] >= 70]
        if not scored:
            print("[INFO] No hot leads yet. Keep posting content.")
            return

    # Display
    display = scored if args.all else scored[:10]
    print(f"Total leads: {len(leads)} | Showing: {len(display)}\n")

    for i, lead in enumerate(display, 1):
        at = f"@{lead['username']}" if lead['username'] else f"ID:{lead['user_id']}"
        print(f"  {i}. {lead['classification']} {lead['name']} ({at})")
        print(f"     Score: {lead['score']}/100 | Messages: {lead['msg_count']}")
        if lead['signals']:
            print(f"     Signals: {'; '.join(lead['signals'][:3])}")
        print()

    # Save scores
    score_data = {
        "last_scored": datetime.now().isoformat(),
        "total_leads": len(leads),
        "leads": {s["user_id"]: {"score": s["score"], "classification": s["classification"]}
                  for s in scored}
    }
    save_scores(score_data)

    # Stats
    hot = len([s for s in scored if s["score"] >= 70])
    warm = len([s for s in scored if 50 <= s["score"] < 70])
    cool = len([s for s in scored if 25 <= s["score"] < 50])
    cold = len([s for s in scored if s["score"] < 25])

    summary = f"Lead Pipeline: {hot} hot / {warm} warm / {cool} cool / {cold} cold"
    print(f"\n{summary}")

    # Telegram notification for hot leads
    if not args.silent and hot > 0:
        hot_leads = [s for s in scored if s["score"] >= 70]
        lines = [f"<b>\U0001f525 HOT LEADS — {datetime.now().strftime('%H:%M')}</b>", ""]
        for lead in hot_leads[:5]:
            at = f"@{lead['username']}" if lead['username'] else lead['name']
            lines.append(f"\U0001f525 {at}: {lead['score']}/100")
            lines.append(f"   {'; '.join(lead['signals'][:2])}")
        lines.append(f"\n{summary}")
        notify("\n".join(lines))
        print("[OK] Hot lead alert sent to owner")


if __name__ == "__main__":
    main()
