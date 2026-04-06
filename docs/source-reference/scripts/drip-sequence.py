#!/usr/bin/env python3
"""
Bot-Wave Lead Nurture Drip Sequence — automated follow-up for Telegram leads.

When someone DMs @sgk1904 and receives the free blueprint,
this script sends timed follow-up messages over the next 7 days to convert
them into paying subscribers.

Schedule:
  - Day 0: Handled by the OpenClaw gateway bot (sends blueprint)
  - Day 1: Helpful quick-win tip
  - Day 3: Pain-point discovery question
  - Day 5: Social proof + Rookie plan CTA
  - Day 7: Scarcity/urgency + Stripe link

Each message is lightly personalized via xAI Grok so it doesn't feel templated.

Usage:
    python3 drip-sequence.py              # Normal run (cron every 6 hours)
    python3 drip-sequence.py --dry-run    # Preview messages without sending
    python3 drip-sequence.py --status     # Print lead stats
    python3 drip-sequence.py --ingest     # Pull new leads from getUpdates only (no sends)

Cron (every 6 hours):
    0 */6 * * * /usr/bin/python3 /home/gringo/.openclaw/scripts/drip-sequence.py >> /home/gringo/.openclaw/logs/drip.log 2>&1
"""

import os
import sys
import json
import time
import random
import argparse
import urllib.request
import urllib.parse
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

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BUSINESS_BOT_TOKEN", "")
XAI_API_KEY = os.environ.get("XAI_API_KEY", "")  # kept for fallback
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
CEREBRAS_API_KEY = os.environ.get("CEREBRAS_API_KEY", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
TELEGRAM_OWNER_ID = "8711428786"

AI_PROVIDERS = [
    ("https://api.groq.com/openai/v1/chat/completions", GROQ_API_KEY, "llama-3.3-70b-versatile"),
    ("https://api.cerebras.ai/v1/chat/completions", CEREBRAS_API_KEY, "llama3.1-8b"),
    ("https://models.github.ai/inference/chat/completions", GITHUB_TOKEN, "Llama-3.3-70b-Instruct"),
    ("https://openrouter.ai/api/v1/chat/completions", OPENROUTER_API_KEY, "meta-llama/llama-3.3-70b-instruct:free"),
    ("https://api.x.ai/v1/chat/completions", XAI_API_KEY, "grok-3-mini-latest"),
]

LEADS_FILE = Path.home() / ".openclaw" / "logs" / "leads.json"
OFFSET_FILE = Path.home() / ".openclaw" / "telegram" / "drip-offset.json"
LOG_DIR = Path.home() / ".openclaw" / "logs"

# Stripe links
STRIPE_ROOKIE = "https://buy.stripe.com/cNi6oG0IV0JgccT1zkgrS0y"
STRIPE_BUILDER = "https://buy.stripe.com/9B6aEW2R377E0ubcdYgrS0z"
STRIPE_BOSS = "https://buy.stripe.com/bJecN40IVbnU2Cj1zkgrS0A"

# Bot username (without @) — used to filter out the bot's own messages
BOT_USERNAME = "sgk1904"

# Max leads to process per run (safety valve)
MAX_SENDS_PER_RUN = 30

# ---------------------------------------------------------------------------
# Drip message templates — keyed by day number since first contact
# ---------------------------------------------------------------------------
DRIP_MESSAGES = {
    1: {
        "tag": "day1_quickwin",
        "template": (
            "Hey! Did you get a chance to check out the blueprint? "
            "Here's a quick win you can do in 5 minutes: "
            "pick ONE repetitive task you do every day — answering FAQs, sending follow-ups, "
            "posting updates — and write down exactly what you say/do each time. "
            "That's your first automation candidate. Seriously, that list is step one "
            "to saving hours every week. Let me know what you picked!"
        ),
        "personalize_hint": (
            "Rewrite this Day 1 follow-up message in a warm, casual tone. "
            "Keep the core advice (pick one repetitive task and document it). "
            "Vary the wording so it feels fresh and personal. "
            "Keep it under 500 characters. Do NOT add links."
        ),
    },
    3: {
        "tag": "day3_painpoint",
        "template": (
            "Quick question \u2014 what's the #1 task in your business you'd love to automate? "
            "I built 9 bots that handle 1000+ actions/week. "
            "DM me your biggest pain point and I'll tell you which bot solves it."
        ),
        "personalize_hint": (
            "Rewrite this Day 3 follow-up asking about their biggest automation pain point. "
            "Keep the stat (9 bots, 1000+ actions/week). "
            "Make it conversational and curious, not salesy. "
            "Keep it under 400 characters. Do NOT add links."
        ),
    },
    5: {
        "tag": "day5_socialproof",
        "template": (
            "Just helped a small business owner set up their first bot. Took 15 minutes. "
            "They're now saving 3 hours/week on customer follow-ups alone. "
            "Want the same? Our Rookie plan is just $9/mo \u2014 you get a full AI assistant "
            f"that works 24/7. Check it out: {STRIPE_ROOKIE}"
        ),
        "personalize_hint": (
            "Rewrite this Day 5 social proof message. Keep the story about helping a "
            "small business owner save time with a bot. Vary the specific task they automated "
            "(customer follow-ups, appointment scheduling, inventory alerts, quote generation, etc). "
            "Keep the $9/mo Rookie plan mention and the Stripe link EXACTLY as provided. "
            "Keep it under 500 characters."
        ),
    },
    7: {
        "tag": "day7_scarcity",
        "template": (
            "Heads up \u2014 we're only keeping the $9/mo Rookie pricing for the first 50 subscribers. "
            "After that it goes to $19/mo. You already have the blueprint \u2014 "
            f"this is the easiest next step to start automating for real. Lock it in: {STRIPE_ROOKIE}"
        ),
        "personalize_hint": (
            "Rewrite this Day 7 urgency/scarcity message. Keep the core offer: "
            "$9/mo Rookie pricing is limited to first 50 subscribers, then it goes to $19/mo. "
            "Keep the Stripe link EXACTLY as provided. Add a brief personal touch. "
            "Keep it under 500 characters."
        ),
    },
}

# All valid drip day numbers in order
DRIP_DAYS = sorted(DRIP_MESSAGES.keys())

# ---------------------------------------------------------------------------
# Helpers — Telegram API
# ---------------------------------------------------------------------------
def tg_api(method, params=None):
    """Call a Telegram Bot API method. Returns parsed JSON or None on error."""
    if not TELEGRAM_BOT_TOKEN:
        print("[ERROR] TELEGRAM_BUSINESS_BOT_TOKEN not set")
        return None
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/{method}"
    if params:
        data = json.dumps(params).encode()
    else:
        data = None
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "User-Agent": "Bot-Wave-Drip/1.0"},
    )
    try:
        resp = urllib.request.urlopen(req, timeout=30)
        result = json.loads(resp.read())
        if not result.get("ok"):
            print(f"[WARN] Telegram API {method} returned ok=false: {result}")
            return None
        return result.get("result")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        print(f"[ERROR] Telegram API {method} HTTP {e.code}: {body}")
        return None
    except Exception as e:
        print(f"[ERROR] Telegram API {method} failed: {e}")
        return None


def send_message(chat_id, text):
    """Send a text message via Telegram. Returns True on success."""
    result = tg_api("sendMessage", {
        "chat_id": chat_id,
        "text": text[:4096],
        "disable_web_page_preview": False,
    })
    return result is not None


def notify_owner(text):
    """Send a notification to the bot owner."""
    send_message(TELEGRAM_OWNER_ID, text[:4096])


# ---------------------------------------------------------------------------
# Helpers — xAI Grok personalization
# ---------------------------------------------------------------------------
def personalize_message(template, hint, user_first_name=""):
    """Use AI to lightly rewrite a drip message so it doesn't feel canned."""
    if not (GROQ_API_KEY or OPENROUTER_API_KEY or XAI_API_KEY):
        return template

    name_line = ""
    if user_first_name:
        name_line = f"The recipient's first name is {user_first_name}. You may use it once naturally, or not at all."

    prompt = f"""{hint}

{name_line}

Original message:
\"\"\"{template}\"\"\"

Rules:
- Return ONLY the rewritten message, nothing else.
- Do NOT wrap it in quotes.
- Keep any Stripe links exactly as they appear.
- Keep it casual, friendly, and human. No corporate speak.
- Do NOT use emojis excessively (1-2 max).
- Do NOT add greetings like "Hi there!" — just start naturally."""

    try:
        resp = None
        for url, key, model in AI_PROVIDERS:
            if not key:
                print(f"  [SKIP] {model}: no API key configured")
                continue
            try:
                payload = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.85, "max_tokens": 300}).encode()
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}", "User-Agent": "Bot-Wave-Drip/1.0"})
                resp = json.loads(urllib.request.urlopen(req, timeout=45).read())
                print(f"  [OK] {model} succeeded")
                break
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
        if not resp:
            return template
        text = resp["choices"][0]["message"]["content"].strip()
        # Strip wrapping quotes if Grok added them
        if text.startswith('"') and text.endswith('"'):
            text = text[1:-1]
        if text.startswith("'") and text.endswith("'"):
            text = text[1:-1]
        # Sanity check: if Grok stripped the Stripe link, restore it
        if STRIPE_ROOKIE in template and STRIPE_ROOKIE not in text:
            text += f"\n\n{STRIPE_ROOKIE}"
        return text.strip()
    except Exception as e:
        print(f"[WARN] Personalization failed, using template: {e}")
        return template


# ---------------------------------------------------------------------------
# Lead storage
# ---------------------------------------------------------------------------
def load_leads():
    """Load leads from JSON file. Structure:
    {
        "<chat_id>": {
            "chat_id": int,
            "first_name": str,
            "username": str | null,
            "first_contact": "ISO-8601",
            "last_update_id": int,
            "sent_messages": ["day1_quickwin", "day3_painpoint", ...],
            "opted_out": false,
            "notes": ""
        }
    }
    """
    if LEADS_FILE.exists():
        try:
            return json.loads(LEADS_FILE.read_text())
        except (json.JSONDecodeError, OSError) as e:
            print(f"[WARN] Failed to load leads file, starting fresh: {e}")
    return {}


def save_leads(leads):
    """Persist leads to JSON file with atomic write."""
    LEADS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEADS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(leads, indent=2, ensure_ascii=False))
    tmp.rename(LEADS_FILE)


def load_offset():
    """Load the Telegram getUpdates offset for drip ingestion."""
    if OFFSET_FILE.exists():
        try:
            data = json.loads(OFFSET_FILE.read_text())
            return data.get("offset", 0)
        except (json.JSONDecodeError, OSError):
            pass
    return 0


def save_offset(offset):
    """Persist the getUpdates offset."""
    OFFSET_FILE.parent.mkdir(parents=True, exist_ok=True)
    OFFSET_FILE.write_text(json.dumps({"offset": offset}, indent=2))


# ---------------------------------------------------------------------------
# Ingest new leads from Telegram getUpdates
# ---------------------------------------------------------------------------
def ingest_leads(leads):
    """Poll getUpdates for new DMs to the bot. Returns count of new leads added."""
    offset = load_offset()
    params = {"timeout": 5, "allowed_updates": ["message"]}
    if offset:
        params["offset"] = offset

    updates = tg_api("getUpdates", params)
    if not updates:
        return 0

    new_count = 0
    max_update_id = offset

    for update in updates:
        update_id = update.get("update_id", 0)
        if update_id > max_update_id:
            max_update_id = update_id

        msg = update.get("message")
        if not msg:
            continue

        chat = msg.get("chat", {})
        chat_id = str(chat.get("id", ""))
        chat_type = chat.get("type", "")

        # Only care about private (DM) messages
        if chat_type != "private":
            continue

        # Skip messages from the owner (they're not a lead)
        if chat_id == TELEGRAM_OWNER_ID:
            continue

        # Skip if this user is already tracked
        if chat_id in leads:
            # Update the last_update_id so we know they're still active
            leads[chat_id]["last_update_id"] = update_id
            continue

        # New lead
        first_name = chat.get("first_name", "")
        username = chat.get("username")
        msg_date = msg.get("date", 0)
        # Convert Unix timestamp to ISO
        if msg_date:
            first_contact = datetime.fromtimestamp(msg_date, tz=timezone.utc).isoformat()
        else:
            first_contact = datetime.now(timezone.utc).isoformat()

        leads[chat_id] = {
            "chat_id": int(chat_id),
            "first_name": first_name,
            "username": username,
            "first_contact": first_contact,
            "last_update_id": update_id,
            "sent_messages": [],
            "opted_out": False,
            "notes": "",
        }
        new_count += 1
        print(f"[NEW LEAD] {first_name} (@{username or '?'}) — chat {chat_id}")

    # Save offset: next poll starts after the highest update_id we saw
    if max_update_id >= offset:
        save_offset(max_update_id + 1)

    return new_count


# ---------------------------------------------------------------------------
# Determine which drip message a lead should receive next
# ---------------------------------------------------------------------------
def get_pending_drip(lead):
    """Return (day_number, drip_config) for the next message to send, or None."""
    if lead.get("opted_out"):
        return None

    first_contact_str = lead.get("first_contact", "")
    if not first_contact_str:
        return None

    # Parse first_contact timestamp
    try:
        # Handle both aware and naive ISO timestamps
        fc = datetime.fromisoformat(first_contact_str.replace("Z", "+00:00"))
        if fc.tzinfo is None:
            fc = fc.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None

    now = datetime.now(timezone.utc)
    days_since = (now - fc).total_seconds() / 86400.0

    sent = set(lead.get("sent_messages", []))

    for day in DRIP_DAYS:
        drip = DRIP_MESSAGES[day]
        tag = drip["tag"]

        # Already sent this one
        if tag in sent:
            continue

        # Is it time yet?  We send on or after the target day.
        # For example, day 1 drip is eligible once 1.0 days have elapsed.
        if days_since >= float(day):
            return (day, drip)

    # All drips sent or not yet time
    return None


# ---------------------------------------------------------------------------
# Core drip processing
# ---------------------------------------------------------------------------
def process_drips(leads, dry_run=False):
    """Walk all leads and send any due drip messages. Returns stats dict."""
    stats = {"checked": 0, "sent": 0, "errors": 0, "skipped": 0}
    sent_details = []

    for chat_id, lead in leads.items():
        stats["checked"] += 1

        if lead.get("opted_out"):
            stats["skipped"] += 1
            continue

        pending = get_pending_drip(lead)
        if pending is None:
            continue

        day_num, drip = pending
        tag = drip["tag"]
        template = drip["template"]
        hint = drip["personalize_hint"]
        first_name = lead.get("first_name", "")

        # Personalize via Grok
        message = personalize_message(template, hint, first_name)

        if dry_run:
            username = lead.get("username") or "?"
            print(f"\n[DRY RUN] To: {first_name} (@{username}) | Day {day_num} ({tag})")
            print(f"  Message: {message[:200]}...")
            stats["sent"] += 1
            sent_details.append(f"{first_name} (@{username}) -> {tag}")
            continue

        # Send the message
        print(f"[SEND] Day {day_num} to {first_name} (@{lead.get('username', '?')}) chat={chat_id}")
        success = send_message(int(chat_id), message)

        if success:
            lead.setdefault("sent_messages", []).append(tag)
            lead[f"sent_{tag}_at"] = datetime.now(timezone.utc).isoformat()
            stats["sent"] += 1
            sent_details.append(f"{first_name} (@{lead.get('username', '?')}) -> {tag}")
            print(f"  [OK] Delivered {tag}")
        else:
            stats["errors"] += 1
            print(f"  [ERROR] Failed to deliver {tag}")
            # If we get a 403 (blocked), mark as opted out
            lead["notes"] = (lead.get("notes", "") + f" | send_error_{tag}_{datetime.now(timezone.utc).date()}").strip(" |")

        # Throttle between sends to avoid rate limits
        if stats["sent"] < MAX_SENDS_PER_RUN:
            time.sleep(random.uniform(1.5, 4.0))
        else:
            print(f"[LIMIT] Reached max sends per run ({MAX_SENDS_PER_RUN})")
            break

    return stats, sent_details


# ---------------------------------------------------------------------------
# Status report
# ---------------------------------------------------------------------------
def print_status(leads):
    """Print a summary of all leads and their drip progress."""
    total = len(leads)
    opted_out = sum(1 for l in leads.values() if l.get("opted_out"))
    active = total - opted_out

    # Count by drip stage
    stage_counts = {tag: 0 for drip in DRIP_MESSAGES.values() for tag in [drip["tag"]]}
    stage_counts["completed"] = 0
    stage_counts["new"] = 0

    for lead in leads.values():
        sent = set(lead.get("sent_messages", []))
        if not sent:
            stage_counts["new"] += 1
        elif all(DRIP_MESSAGES[d]["tag"] in sent for d in DRIP_DAYS):
            stage_counts["completed"] += 1
        else:
            # Find the last sent drip
            for day in reversed(DRIP_DAYS):
                tag = DRIP_MESSAGES[day]["tag"]
                if tag in sent:
                    stage_counts[tag] += 1
                    break

    print(f"\n{'='*50}")
    print(f"  LEAD NURTURE STATUS — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*50}")
    print(f"  Total leads:  {total}")
    print(f"  Active:       {active}")
    print(f"  Opted out:    {opted_out}")
    print(f"")
    print(f"  Funnel breakdown:")
    print(f"    New (Day 0 only):     {stage_counts.get('new', 0)}")
    for day in DRIP_DAYS:
        tag = DRIP_MESSAGES[day]["tag"]
        print(f"    Last sent Day {day} ({tag}): {stage_counts.get(tag, 0)}")
    print(f"    Completed (all sent): {stage_counts.get('completed', 0)}")
    print(f"{'='*50}")

    # Show recent leads (last 10)
    if leads:
        print(f"\n  Recent leads (newest first):")
        sorted_leads = sorted(
            leads.values(),
            key=lambda l: l.get("first_contact", ""),
            reverse=True,
        )
        for lead in sorted_leads[:10]:
            name = lead.get("first_name", "?")
            uname = lead.get("username") or "?"
            fc = lead.get("first_contact", "?")[:10]
            sent_count = len(lead.get("sent_messages", []))
            status = "opted_out" if lead.get("opted_out") else f"{sent_count}/{len(DRIP_DAYS)} drips"
            print(f"    {name} (@{uname}) | joined {fc} | {status}")
    print()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Bot-Wave Lead Nurture Drip Sequence"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Preview drip messages without sending",
    )
    parser.add_argument(
        "--status", action="store_true",
        help="Print lead funnel status and exit",
    )
    parser.add_argument(
        "--ingest", action="store_true",
        help="Ingest new leads from getUpdates only (no sends)",
    )
    parser.add_argument(
        "--no-ingest", action="store_true",
        help="Skip getUpdates ingestion (process existing leads only)",
    )
    args = parser.parse_args()

    print(f"=== Bot-Wave Drip Sequence — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===")

    if not TELEGRAM_BOT_TOKEN:
        print("[FATAL] TELEGRAM_BUSINESS_BOT_TOKEN is not set. Exiting.")
        sys.exit(1)

    # Load existing leads
    leads = load_leads()
    print(f"[OK] Loaded {len(leads)} existing leads")

    # Status-only mode
    if args.status:
        print_status(leads)
        return

    # Ingest new leads from Telegram (unless --no-ingest)
    if not args.no_ingest:
        print("\n[INGEST] Polling getUpdates for new DMs...")
        new_count = ingest_leads(leads)
        if new_count:
            print(f"[OK] Ingested {new_count} new lead(s)")
            save_leads(leads)
        else:
            print("[OK] No new leads")

    # Ingest-only mode: save and exit
    if args.ingest:
        save_leads(leads)
        print("[DONE] Ingest-only mode. Exiting.")
        return

    # Process drip messages
    if not leads:
        print("[OK] No leads to process. Exiting.")
        return

    print(f"\n[DRIP] Processing {len(leads)} leads...")
    stats, sent_details = process_drips(leads, dry_run=args.dry_run)

    # Save updated leads (with sent_messages flags)
    if not args.dry_run:
        save_leads(leads)

    # Summary
    print(f"\n[SUMMARY] Checked: {stats['checked']} | Sent: {stats['sent']} | Errors: {stats['errors']} | Skipped: {stats['skipped']}")

    # Notify owner if messages were sent (and not dry run)
    if sent_details and not args.dry_run:
        report_lines = [
            f"Drip report \u2014 {datetime.now().strftime('%b %d %H:%M')}",
            f"Sent {stats['sent']} message(s):",
        ]
        for detail in sent_details[:15]:
            report_lines.append(f"  {detail}")
        if len(sent_details) > 15:
            report_lines.append(f"  ...and {len(sent_details) - 15} more")
        notify_owner("\n".join(report_lines))
        print("[OK] Owner notified")

    if args.dry_run:
        print("\n[DRY RUN] No messages were actually sent.")


if __name__ == "__main__":
    main()
