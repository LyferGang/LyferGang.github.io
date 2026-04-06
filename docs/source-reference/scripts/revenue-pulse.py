#!/usr/bin/env python3
"""
Bot-Wave Revenue Pulse — real-time financial dashboard.

Queries Stripe for revenue data and builds a clean financial report:
  - MRR (Monthly Recurring Revenue)
  - Total revenue this month
  - Active subscriptions by tier
  - Recent sales
  - Conversion funnel stats

Usage:
    python3 revenue-pulse.py              # Full revenue report
    python3 revenue-pulse.py --today      # Today's sales only
    python3 revenue-pulse.py --mrr        # MRR breakdown only
    python3 revenue-pulse.py --json       # Raw JSON output

Cron (daily 9am and 9pm):
    0 9,21 * * * /usr/bin/python3 /home/gringo/.openclaw/scripts/revenue-pulse.py >> /home/gringo/.openclaw/logs/revenue.log 2>&1
"""

import os
import sys
import json
import time
import urllib.request
import urllib.error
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

# Load Stripe key from vault
sys.path.insert(0, str(Path.home() / ".openclaw" / "scripts"))
try:
    from vault import load_vault
    _vault = load_vault(os.environ.get("OPENCLAW_VAULT_PASS"))
except Exception:
    _vault = {}

STRIPE_SECRET_KEY = _vault.get("STRIPE_SECRET_KEY", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_OWNER_ID = "8711428786"

REVENUE_FILE = Path.home() / ".openclaw" / "logs" / "revenue-history.json"

# Tier mapping (Stripe price amount → tier name)
TIER_MAP = {
    900: "Rookie ($9/mo)",
    2900: "Builder ($29/mo)",
    7900: "Boss ($79/mo)",
    14900: "Blueprint ($149)",
    29900: "Done-For-You ($299)",
    4900: "Consultation ($49)",
}


def stripe_api(endpoint, params=None):
    """Call Stripe API."""
    if not STRIPE_SECRET_KEY:
        return None
    url = f"https://api.stripe.com/v1/{endpoint}"
    if params:
        url += "?" + "&".join(f"{k}={v}" for k, v in params.items())
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {STRIPE_SECRET_KEY}",
            "User-Agent": "Bot-Wave-Revenue/1.0"
        }
    )
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode() if e.fp else ""
        print(f"[WARN] Stripe API error: {e.code} — {body[:100]}")
        return None
    except Exception as e:
        print(f"[WARN] Stripe API failed: {e}")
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
        headers={"Content-Type": "application/json", "User-Agent": "Bot-Wave-Revenue/1.0"}
    )
    try:
        urllib.request.urlopen(req, timeout=15)
    except Exception:
        pass


def get_subscriptions():
    """Get active subscription breakdown."""
    subs = stripe_api("subscriptions", {"status": "active", "limit": "100"})
    if not subs:
        return {}

    breakdown = {}
    for sub in subs.get("data", []):
        for item in sub.get("items", {}).get("data", []):
            amount = item.get("price", {}).get("unit_amount", 0)
            tier = TIER_MAP.get(amount, f"Unknown (${amount/100:.2f})")
            breakdown[tier] = breakdown.get(tier, 0) + 1

    return breakdown


def get_revenue_period(days=30):
    """Get total revenue for a period."""
    since = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())
    charges = stripe_api("charges", {
        "created[gte]": str(since),
        "limit": "100",
        "status": "succeeded"
    })
    if not charges:
        return 0, 0, []

    total = 0
    count = 0
    recent = []
    for charge in charges.get("data", []):
        amount = charge.get("amount", 0)
        total += amount
        count += 1
        if len(recent) < 5:
            created = datetime.fromtimestamp(charge.get("created", 0))
            recent.append({
                "amount": amount / 100,
                "date": created.strftime("%m/%d %H:%M"),
                "description": charge.get("description", "")[:40],
            })

    return total / 100, count, recent


def get_today_revenue():
    """Get today's revenue."""
    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    charges = stripe_api("charges", {
        "created[gte]": str(int(start_of_day.timestamp())),
        "limit": "100",
        "status": "succeeded"
    })
    if not charges:
        return 0, 0

    total = sum(c.get("amount", 0) for c in charges.get("data", []))
    count = len(charges.get("data", []))
    return total / 100, count


def calculate_mrr(subscriptions):
    """Calculate MRR from subscription breakdown."""
    mrr = 0
    for tier, count in subscriptions.items():
        # Extract monthly amount from tier name
        if "$9/mo" in tier:
            mrr += 9 * count
        elif "$29/mo" in tier:
            mrr += 29 * count
        elif "$79/mo" in tier:
            mrr += 79 * count
    return mrr


def render_report(subs, month_rev, month_count, today_rev, today_count, recent, mrr):
    """Build the revenue dashboard."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"<b>\U0001f4b0 REVENUE PULSE — {now}</b>", ""]

    # MRR
    lines.append(f"<b>MRR: ${mrr:.2f}/mo</b>")
    if subs:
        for tier, count in sorted(subs.items()):
            lines.append(f"  {count}x {tier}")
    else:
        lines.append("  No active subscriptions yet")

    # This month
    lines.append(f"\n<b>This Month:</b>")
    lines.append(f"  Revenue: ${month_rev:.2f} ({month_count} charges)")

    # Today
    lines.append(f"\n<b>Today:</b>")
    if today_count > 0:
        lines.append(f"  \U0001f4b5 ${today_rev:.2f} ({today_count} sale{'s' if today_count > 1 else ''})")
    else:
        lines.append(f"  No sales yet today")

    # Recent sales
    if recent:
        lines.append(f"\n<b>Recent Sales:</b>")
        for sale in recent:
            lines.append(f"  ${sale['amount']:.2f} — {sale['date']}")

    # Growth indicators
    lines.append(f"\n<b>Targets:</b>")
    lines.append(f"  First $100 MRR: {'DONE' if mrr >= 100 else f'${100-mrr:.0f} to go'}")
    lines.append(f"  First $1K MRR: {'DONE' if mrr >= 1000 else f'${1000-mrr:.0f} to go'}")

    lines.append(f"\n<i>Bot-Wave — Empire runs 24/7. Collect check.</i>")
    return "\n".join(lines)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Bot-Wave Revenue Pulse")
    parser.add_argument("--today", action="store_true", help="Today only")
    parser.add_argument("--mrr", action="store_true", help="MRR only")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--silent", action="store_true", help="No Telegram notification")
    args = parser.parse_args()

    print(f"=== Bot-Wave Revenue Pulse — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===\n")

    if not STRIPE_SECRET_KEY:
        print("[ERROR] Stripe secret key not found in vault")
        print("[TIP] Add STRIPE_SECRET_KEY to vault: python3 vault.py --set STRIPE_SECRET_KEY <key>")
        return

    # Pull data
    print("[STRIPE] Fetching subscription data...")
    subs = get_subscriptions()
    mrr = calculate_mrr(subs)
    print(f"  MRR: ${mrr:.2f} ({sum(subs.values())} active subs)")

    print("[STRIPE] Fetching monthly revenue...")
    month_rev, month_count, recent = get_revenue_period(30)
    print(f"  This month: ${month_rev:.2f} ({month_count} charges)")

    print("[STRIPE] Fetching today's revenue...")
    today_rev, today_count = get_today_revenue()
    print(f"  Today: ${today_rev:.2f} ({today_count} charges)")

    if args.json:
        data = {
            "timestamp": datetime.now().isoformat(),
            "mrr": mrr,
            "subscriptions": subs,
            "month_revenue": month_rev,
            "month_charges": month_count,
            "today_revenue": today_rev,
            "today_charges": today_count,
            "recent_sales": recent,
        }
        print(json.dumps(data, indent=2))
        return

    if args.mrr:
        print(f"\nMRR: ${mrr:.2f}")
        for tier, count in sorted(subs.items()):
            print(f"  {count}x {tier}")
        return

    if args.today:
        if today_count:
            print(f"\nToday: ${today_rev:.2f} ({today_count} sales)")
        else:
            print("\nNo sales yet today. Keep grinding.")
        return

    # Full report
    report = render_report(subs, month_rev, month_count, today_rev, today_count, recent, mrr)
    plain = report.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "")
    print(f"\n{'='*60}")
    print(plain)

    # Save history
    REVENUE_FILE.parent.mkdir(exist_ok=True)
    history = []
    if REVENUE_FILE.exists():
        try:
            history = json.loads(REVENUE_FILE.read_text())
        except Exception:
            pass
    history.append({
        "ts": datetime.now().isoformat(),
        "mrr": mrr,
        "month_rev": month_rev,
        "today_rev": today_rev,
        "subs": sum(subs.values()),
    })
    history = history[-365:]  # Keep 1 year
    REVENUE_FILE.write_text(json.dumps(history, indent=2))

    if not args.silent:
        notify(report)
        print("\n[OK] Revenue report sent to owner")


if __name__ == "__main__":
    main()
