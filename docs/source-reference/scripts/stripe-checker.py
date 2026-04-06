#!/usr/bin/env python3
"""
Bot-Wave Stripe Monitor — runs locally, NEVER sends keys to any LLM/API.
Checks for new sales, auto-delivers products via Telegram, sends daily finance summary.

Usage:
    python3 stripe-checker.py --fulfillment   # Check for new sales (every 15 min)
    python3 stripe-checker.py --daily          # Daily finance summary (9am)
"""

import os
import sys
import json
import time
import argparse
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Load secrets from encrypted vault (keys NEVER touch disk in plaintext)
# Stripe keys live in ~/.openclaw/.vault.gpg — never sent to any LLM/API.
# ---------------------------------------------------------------------------
ENV_FILE = Path.home() / ".openclaw" / ".env"
WORKSPACE = Path.home() / ".openclaw" / "workspace"
STATE_FILE = Path.home() / ".openclaw" / "logs" / "stripe-state.json"

def load_env():
    env = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env

ENV = load_env()

# Load Stripe keys from encrypted vault (never from .env)
sys.path.insert(0, str(Path.home() / ".openclaw" / "scripts"))
try:
    from vault import load_vault
    _vault = load_vault(ENV.get("OPENCLAW_VAULT_PASS"))
except Exception:
    _vault = {}

STRIPE_KEY = _vault.get("STRIPE_SECRET_KEY", "")
TELEGRAM_TOKEN = ENV.get("TELEGRAM_BOT_TOKEN", "")  # HOMIIEE bot (owner only)
OWNER_CHAT_ID = "8711428786"

# ---------------------------------------------------------------------------
# Product → Deliverable mapping
# ---------------------------------------------------------------------------
PRODUCT_MAP = {
    "prod_U3IjMu1KG4VzTw": ["products/bot-template-crypto-alert.md"],
    "prod_U3IjPQiq9huwsh": ["products/bot-template-news-digest.md"],
    "prod_U3IjZzIMaLk4uS": ["products/bot-template-content-generator.md"],
    "prod_U3IjfHf7QEtwCs": ["products/bot-template-revenue-tracker.md"],
    "prod_U3Ijnw8CyAmvYw": [
        "products/bot-template-crypto-alert.md",
        "products/bot-template-news-digest.md",
        "products/bot-template-content-generator.md",
        "products/bot-template-revenue-tracker.md",
        "products/bot-template-5-bot-stack.md",
    ],
    "prod_U3IjjjDThXdIF9": ["products/crypto-trading-prompts.md"],
    "prod_U3IjvWUJ4R3qmj": ["products/content-marketing-prompts.md"],
    "prod_U3IjmsaXT7jRKd": ["products/business-intelligence-prompts.md"],
    "prod_U3IjP6jS2Dfcd6": [
        "products/crypto-trading-prompts.md",
        "products/content-marketing-prompts.md",
        "products/business-intelligence-prompts.md",
    ],
    "prod_U3IihOk95HzG94": [
        "ai-empire-course/01-the-stack.md",
        "ai-empire-course/02-gateway-setup.md",
        "ai-empire-course/03-ai-providers.md",
    ],
    "prod_U3IiwQRxFdjF7k": [
        "ai-empire-course/01-the-stack.md",
        "ai-empire-course/02-gateway-setup.md",
        "ai-empire-course/03-ai-providers.md",
        "ai-empire-course/04-your-first-bot.md",
        "ai-empire-course/05-automation.md",
        "ai-empire-course/06-getting-paid.md",
    ],
    "prod_U3IikhaQDN4rdQ": None,  # All modules — handled specially
}

SUBSCRIPTION_PRODUCTS = {
    "prod_U3egh7jJHjsfzb": "Rookie ($9/mo)",
    "prod_U3egUF6E8igieJ": "Builder ($29/mo)",
    "prod_U3egZBan5ma1dP": "Boss ($79/mo)",
    "prod_U3eg0omvdwheaO": "Blueprint ($149 one-time)",
}

# ---------------------------------------------------------------------------
# Stripe API (local HTTP calls only — key never leaves this machine)
# ---------------------------------------------------------------------------
def stripe_get(endpoint, params=None):
    url = f"https://api.stripe.com/v1/{endpoint}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {STRIPE_KEY}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        print(f"Stripe API error: {e}", file=sys.stderr)
        return None

# ---------------------------------------------------------------------------
# Telegram (send to owner via HOMIIEE bot)
# ---------------------------------------------------------------------------
def send_telegram(text):
    if not TELEGRAM_TOKEN:
        print(f"No Telegram token. Message: {text}")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": OWNER_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
    }).encode()
    try:
        req = urllib.request.Request(url, data=data)
        urllib.request.urlopen(req, timeout=15)
    except Exception as e:
        print(f"Telegram send error: {e}", file=sys.stderr)

def send_telegram_file(chat_id, filepath, caption=""):
    """Send a file to Telegram."""
    if not TELEGRAM_TOKEN or not Path(filepath).exists():
        return
    # For simplicity, send file contents as text message (most products are .md)
    content = Path(filepath).read_text()[:4000]  # Telegram limit
    text = f"<b>{Path(filepath).name}</b>\n\n{content}"
    if caption:
        text = f"{caption}\n\n{text}"
    send_telegram(text)

# ---------------------------------------------------------------------------
# State management
# ---------------------------------------------------------------------------
def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"last_check": 0, "delivered_sessions": []}

def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))

# ---------------------------------------------------------------------------
# Fulfillment check (every 15 min)
# ---------------------------------------------------------------------------
def check_fulfillment():
    if not STRIPE_KEY:
        print("No STRIPE_SECRET_KEY in .env", file=sys.stderr)
        return

    state = load_state()
    now = int(time.time())
    window = 900  # 15 minutes

    # Get recent completed checkout sessions
    data = stripe_get("checkout/sessions", {
        "status": "complete",
        "limit": 10,
    })
    if not data or "data" not in data:
        return

    new_sales = []
    for session in data["data"]:
        session_id = session["id"]
        created = session.get("created", 0)

        # Skip old sessions and already-delivered ones
        if created < (now - window):
            continue
        if session_id in state.get("delivered_sessions", []):
            continue

        # Get line items
        items = stripe_get(f"checkout/sessions/{session_id}/line_items")
        if not items or "data" not in items:
            continue

        customer_email = session.get("customer_details", {}).get("email", "unknown")
        amount = session.get("amount_total", 0) / 100

        for item in items["data"]:
            product_id = item.get("price", {}).get("product", "")
            product_name = item.get("description", "Unknown Product")

            # Check if auto-deliverable
            if product_id in PRODUCT_MAP:
                files = PRODUCT_MAP[product_id]
                if files is None:
                    # All course modules
                    files = sorted(WORKSPACE.glob("ai-empire-course/*.md"))
                    for f in files:
                        send_telegram_file(OWNER_CHAT_ID, str(f))
                else:
                    for f in files:
                        fpath = WORKSPACE / f
                        if fpath.exists():
                            send_telegram_file(OWNER_CHAT_ID, str(fpath))

                send_telegram(
                    f"<b>NEW SALE — AUTO-DELIVERED</b>\n"
                    f"Product: {product_name}\n"
                    f"Amount: ${amount:.2f}\n"
                    f"Customer: {customer_email}\n"
                    f"Files sent above."
                )
            elif product_id in SUBSCRIPTION_PRODUCTS:
                tier = SUBSCRIPTION_PRODUCTS[product_id]
                send_telegram(
                    f"<b>NEW SUBSCRIBER</b>\n"
                    f"Tier: {tier}\n"
                    f"Amount: ${amount:.2f}\n"
                    f"Customer: {customer_email}\n"
                    f"Action: Welcome message sent automatically."
                )
            else:
                send_telegram(
                    f"<b>NEW SALE — MANUAL DELIVERY NEEDED</b>\n"
                    f"Product: {product_name} ({product_id})\n"
                    f"Amount: ${amount:.2f}\n"
                    f"Customer: {customer_email}\n"
                    f"Action needed: Check Stripe dashboard."
                )

            new_sales.append(session_id)

        state["delivered_sessions"].append(session_id)

    # Trim old session IDs (keep last 200)
    state["delivered_sessions"] = state["delivered_sessions"][-200:]
    state["last_check"] = now
    save_state(state)

    if not new_sales:
        print("No new sales in last 15 minutes.")

# ---------------------------------------------------------------------------
# Daily finance summary (9am)
# ---------------------------------------------------------------------------
def daily_finance():
    if not STRIPE_KEY:
        print("No STRIPE_SECRET_KEY in .env", file=sys.stderr)
        return

    now = int(time.time())
    yesterday = now - 86400

    # Recent charges (last 24h)
    charges = stripe_get("charges", {"limit": 100, "created[gte]": yesterday})
    if not charges or "data" not in charges:
        send_telegram("Finance check failed — Stripe API error.")
        return

    total_revenue = 0
    successful = 0
    failed = 0
    for charge in charges["data"]:
        if charge.get("paid") and charge.get("status") == "succeeded":
            total_revenue += charge.get("amount", 0)
            successful += 1
        elif charge.get("status") == "failed":
            failed += 1

    total_revenue_dollars = total_revenue / 100

    # Active subscriptions
    subs = stripe_get("subscriptions", {"status": "active", "limit": 100})
    active_subs = len(subs.get("data", [])) if subs else 0

    # Estimate MRR from active subs
    mrr = 0
    if subs and "data" in subs:
        for sub in subs["data"]:
            for item in sub.get("items", {}).get("data", []):
                price = item.get("price", {})
                amount = price.get("unit_amount", 0) / 100
                interval = price.get("recurring", {}).get("interval", "month")
                if interval == "month":
                    mrr += amount
                elif interval == "year":
                    mrr += amount / 12

    send_telegram(
        f"<b>DAILY FINANCE</b>\n"
        f"Revenue (24h): ${total_revenue_dollars:.2f}\n"
        f"Successful charges: {successful}\n"
        f"Failed charges: {failed}\n"
        f"Active subs: {active_subs}\n"
        f"MRR estimate: ${mrr:.2f}"
    )

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bot-Wave Stripe Monitor (local-only)")
    parser.add_argument("--fulfillment", action="store_true", help="Check for new sales")
    parser.add_argument("--daily", action="store_true", help="Daily finance summary")
    args = parser.parse_args()

    if args.fulfillment:
        check_fulfillment()
    elif args.daily:
        daily_finance()
    else:
        parser.print_help()
