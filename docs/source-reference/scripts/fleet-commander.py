#!/usr/bin/env python3
"""
Bot-Wave Fleet Commander — the nerve center of the bot army.

Monitors every API provider, every bot, every cron job, and the gateway itself.
Sends a visual command-center dashboard to the owner via Telegram.
Auto-detects failures and suggests recovery actions.

Usage:
    python3 fleet-commander.py              # Full fleet status report
    python3 fleet-commander.py --quick      # API health check only (30 sec)
    python3 fleet-commander.py --fix        # Auto-fix common issues
    python3 fleet-commander.py --providers  # Provider benchmark only

Cron (every 6 hours):
    0 */6 * * * /usr/bin/python3 /home/gringo/.openclaw/scripts/fleet-commander.py >> /home/gringo/.openclaw/logs/fleet.log 2>&1
"""

import os
import sys
import json
import time
import urllib.request
import urllib.error
from datetime import datetime, timedelta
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
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
CEREBRAS_API_KEY = os.environ.get("CEREBRAS_API_KEY", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
XAI_API_KEY = os.environ.get("XAI_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_OWNER_ID = "8711428786"

JOBS_FILE = Path.home() / ".openclaw" / "cron" / "jobs.json"
LOGS_DIR = Path.home() / ".openclaw" / "logs"
GATEWAY_PORT = 1235
STATE_FILE = LOGS_DIR / "fleet-state.json"

# Provider configs: (name, url, key, model, tier)
PROVIDERS = [
    ("Groq", "https://api.groq.com/openai/v1/chat/completions",
     GROQ_API_KEY, "llama-3.3-70b-versatile", "FREE"),
    ("Cerebras", "https://api.cerebras.ai/v1/chat/completions",
     CEREBRAS_API_KEY, "llama3.1-8b", "FREE"),
    ("GitHub", "https://models.github.ai/inference/chat/completions",
     GITHUB_TOKEN, "Llama-3.3-70b-Instruct", "FREE"),
    ("OpenRouter", "https://openrouter.ai/api/v1/chat/completions",
     OPENROUTER_API_KEY, "meta-llama/llama-3.3-70b-instruct:free", "FREE"),
    ("xAI", "https://api.x.ai/v1/chat/completions",
     XAI_API_KEY, "grok-3-mini-latest", "PAID"),
]


def load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    return {"checks": [], "last_full_run": None, "provider_history": {}}


def save_state(state):
    STATE_FILE.parent.mkdir(exist_ok=True)
    state["checks"] = state["checks"][-100:]
    STATE_FILE.write_text(json.dumps(state, indent=2))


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
        headers={"Content-Type": "application/json", "User-Agent": "Bot-Wave-Fleet/1.0"}
    )
    try:
        urllib.request.urlopen(req, timeout=15)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Health checks
# ---------------------------------------------------------------------------
def check_provider(name, url, key, model, tier):
    """Ping a provider with a minimal request. Returns (status, latency_ms, detail)."""
    if not key:
        return ("NOKEY", 0, "No API key configured")

    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
        "max_tokens": 5,
        "temperature": 0
    }).encode()

    req = urllib.request.Request(
        url, data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "User-Agent": "Bot-Wave-Fleet/1.0"
        }
    )

    start = time.time()
    try:
        resp = urllib.request.urlopen(req, timeout=20)
        latency = int((time.time() - start) * 1000)
        body = json.loads(resp.read())
        content = body.get("choices", [{}])[0].get("message", {}).get("content", "")
        return ("OK", latency, content.strip()[:50])
    except urllib.error.HTTPError as e:
        latency = int((time.time() - start) * 1000)
        if e.code == 429:
            return ("RATELIMIT", latency, "Rate limited — try later")
        elif e.code in (401, 403):
            return ("BLOCKED", latency, f"HTTP {e.code} — key may be invalid")
        return ("ERROR", latency, f"HTTP {e.code}: {e.reason}")
    except (urllib.error.URLError, TimeoutError) as e:
        latency = int((time.time() - start) * 1000)
        return ("TIMEOUT", latency, str(e)[:60])
    except Exception as e:
        return ("ERROR", 0, str(e)[:60])


def check_gateway():
    """Check if the OpenClaw gateway is responding."""
    try:
        url = f"http://127.0.0.1:{GATEWAY_PORT}/"
        req = urllib.request.Request(url, headers={"User-Agent": "Bot-Wave-Fleet/1.0"})
        resp = urllib.request.urlopen(req, timeout=5)
        return ("OK", resp.status)
    except urllib.error.HTTPError as e:
        # 401/403 means it's running but needs auth — that's fine
        if e.code in (401, 403, 404):
            return ("OK", e.code)
        return ("ERROR", e.code)
    except Exception as e:
        return ("DOWN", str(e)[:40])


def check_local_model():
    """Check if LM Studio local model is responding."""
    payload = json.dumps({
        "model": "qwen3-4b-gemini-triplex-high-reasoning-thinking-heretic-uncensored",
        "messages": [{"role": "user", "content": "OK"}],
        "max_tokens": 3, "temperature": 0
    }).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:1234/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    try:
        start = time.time()
        urllib.request.urlopen(req, timeout=15)
        latency = int((time.time() - start) * 1000)
        return ("OK", latency)
    except Exception:
        return ("DOWN", 0)


def check_cron_jobs():
    """Analyze cron job health from jobs.json."""
    if not JOBS_FILE.exists():
        return []

    jobs = json.loads(JOBS_FILE.read_text()).get("jobs", [])
    results = []
    for job in jobs:
        name = job.get("name", "unknown")
        enabled = job.get("enabled", False)
        state = job.get("state", {})
        errors = state.get("consecutiveErrors", 0)
        last_run = state.get("lastRunAtMs")
        last_duration = state.get("lastDurationMs")
        model = job.get("payload", {}).get("model", "unknown")
        delivery_to = job.get("delivery", {}).get("to", "")

        # Determine target
        is_public = str(delivery_to).startswith("-")

        status = "DISABLED"
        if enabled:
            if errors >= 3:
                status = "FAILING"
            elif errors >= 1:
                status = "WARN"
            else:
                status = "OK"

        results.append({
            "name": name,
            "enabled": enabled,
            "status": status,
            "errors": errors,
            "last_run": last_run,
            "last_duration_ms": last_duration,
            "model": model.split("/")[-1][:25],
            "provider": model.split("/")[0] if "/" in model else "unknown",
            "public": is_public,
        })

    return results


def check_external_apis():
    """Check critical external APIs (CoinGecko, Fear & Greed)."""
    results = []
    apis = [
        ("CoinGecko", "https://api.coingecko.com/api/v3/ping"),
        ("Fear&Greed", "https://api.alternative.me/fng/?limit=1"),
    ]
    for name, url in apis:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Bot-Wave-Fleet/1.0"})
            start = time.time()
            resp = urllib.request.urlopen(req, timeout=10)
            latency = int((time.time() - start) * 1000)
            results.append((name, "OK", latency))
        except Exception as e:
            results.append((name, "DOWN", 0))
    return results


def check_telegram_bots():
    """Check all 3 Telegram bots are alive."""
    tokens = {
        "HOMIIEE": os.environ.get("TELEGRAM_BOT_TOKEN", ""),
        "Mitch": os.environ.get("TELEGRAM_BUSINESS_BOT_TOKEN", ""),
        "Captain": os.environ.get("TELEGRAM_CAPTAIN_BOT_TOKEN", ""),
    }
    results = []
    for name, token in tokens.items():
        if not token:
            results.append((name, "NOTOKEN", ""))
            continue
        try:
            url = f"https://api.telegram.org/bot{token}/getMe"
            resp = json.loads(urllib.request.urlopen(url, timeout=10).read())
            if resp.get("ok"):
                username = resp["result"].get("username", "?")
                results.append((name, "OK", f"@{username}"))
            else:
                results.append((name, "ERROR", str(resp)))
        except Exception as e:
            results.append((name, "ERROR", str(e)[:40]))
    return results


# ---------------------------------------------------------------------------
# Dashboard rendering
# ---------------------------------------------------------------------------
STATUS_ICONS = {
    "OK": "\u2705",       # green check
    "WARN": "\u26a0\ufe0f",       # warning
    "FAILING": "\u274c",   # red X
    "DISABLED": "\u23f8",  # pause
    "DOWN": "\u274c",
    "BLOCKED": "\u26d4",
    "TIMEOUT": "\u23f3",
    "RATELIMIT": "\u26a0\ufe0f",
    "NOKEY": "\u2796",
    "NOTOKEN": "\u2796",
    "ERROR": "\u274c",
}


def render_dashboard(providers, gateway, local_model, jobs, ext_apis, tg_bots):
    """Build the command-center dashboard message."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"<b>\u2699\ufe0f FLEET COMMANDER — {now}</b>", ""]

    # Provider Status
    lines.append("<b>\U0001f916 AI Providers:</b>")
    for name, status, latency, detail, tier in providers:
        icon = STATUS_ICONS.get(status, "\u2753")
        lat_str = f"{latency}ms" if latency else "--"
        tier_tag = f" [{tier}]" if tier == "PAID" else ""
        lines.append(f"  {icon} {name}: {status} ({lat_str}){tier_tag}")

    # Gateway + Local Model
    lines.append("")
    lines.append("<b>\U0001f3e0 Infrastructure:</b>")
    gw_icon = STATUS_ICONS.get(gateway[0], "\u2753")
    lines.append(f"  {gw_icon} Gateway: {gateway[0]} (port {GATEWAY_PORT})")
    lm_icon = STATUS_ICONS.get(local_model[0], "\u2753")
    lm_lat = f" ({local_model[1]}ms)" if local_model[1] else ""
    lines.append(f"  {lm_icon} LM Studio: {local_model[0]}{lm_lat}")

    # Telegram Bots
    lines.append("")
    lines.append("<b>\U0001f4ac Telegram Bots:</b>")
    for name, status, detail in tg_bots:
        icon = STATUS_ICONS.get(status, "\u2753")
        lines.append(f"  {icon} {name}: {detail}" if detail else f"  {icon} {name}: {status}")

    # Cron Jobs
    lines.append("")
    active = [j for j in jobs if j["enabled"]]
    disabled = [j for j in jobs if not j["enabled"]]
    failing = [j for j in active if j["status"] == "FAILING"]

    lines.append(f"<b>\u23f0 Cron Bots: {len(active)} active / {len(disabled)} disabled</b>")
    for j in active:
        icon = STATUS_ICONS.get(j["status"], "\u2753")
        provider_tag = j["provider"][:6]
        target = "\U0001f4e2" if j["public"] else "\U0001f512"
        lines.append(f"  {icon} {j['name'][:20]} [{provider_tag}] {target}")

    if failing:
        lines.append("")
        lines.append("<b>\u26a0\ufe0f ISSUES:</b>")
        for j in failing:
            lines.append(f"  \u274c {j['name']}: {j['errors']} consecutive errors")

    # External APIs
    lines.append("")
    lines.append("<b>\U0001f310 External APIs:</b>")
    for name, status, latency in ext_apis:
        icon = STATUS_ICONS.get(status, "\u2753")
        lat_str = f" ({latency}ms)" if latency else ""
        lines.append(f"  {icon} {name}: {status}{lat_str}")

    # Summary
    lines.append("")
    ok_providers = sum(1 for _, s, _, _, _ in providers if s == "OK")
    total_providers = len([p for p in providers if p[1] != "NOKEY"])
    total_bots = len(active)
    total_actions = total_bots * 1 + 7  # rough estimate: cron jobs + scripts
    lines.append(f"<b>\U0001f4ca Fleet: {ok_providers}/{total_providers} providers | {total_bots} bots | ~{total_actions} actions/day</b>")
    lines.append(f"<i>Next check in 6 hours. Bot-Wave — AI For The Rest of Us.</i>")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Auto-fix
# ---------------------------------------------------------------------------
def auto_fix(providers, jobs):
    """Attempt automatic recovery of common issues."""
    fixes = []

    # Check if primary provider (Groq) is down — suggest failover
    groq_status = next((s for n, s, _, _, _ in providers if n == "Groq"), "UNKNOWN")
    if groq_status != "OK":
        working = [n for n, s, _, _, t in providers if s == "OK" and t == "FREE"]
        if working:
            fixes.append(f"Groq is {groq_status}. Working free providers: {', '.join(working)}")

    # Check for jobs with high error counts
    for j in jobs:
        if j["enabled"] and j["errors"] >= 5:
            fixes.append(f"{j['name']} has {j['errors']} errors — consider disabling or switching provider")

    return fixes


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    import argparse
    parser = argparse.ArgumentParser(description="Bot-Wave Fleet Commander")
    parser.add_argument("--quick", action="store_true", help="API health only")
    parser.add_argument("--fix", action="store_true", help="Auto-fix issues")
    parser.add_argument("--providers", action="store_true", help="Provider benchmark only")
    parser.add_argument("--silent", action="store_true", help="No Telegram notification")
    args = parser.parse_args()

    state = load_state()
    print(f"=== Bot-Wave Fleet Commander — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===\n")

    # 1. Check all AI providers
    print("[PROVIDERS] Testing AI providers...")
    provider_results = []
    for name, url, key, model, tier in PROVIDERS:
        if args.quick and tier == "PAID":
            provider_results.append((name, "SKIP", 0, "Skipped (paid)", tier))
            continue
        status, latency, detail = check_provider(name, url, key, model, tier)
        provider_results.append((name, status, latency, detail, tier))
        icon = STATUS_ICONS.get(status, "?")
        print(f"  {icon} {name}: {status} ({latency}ms) — {detail}")

    if args.providers:
        # Just print provider results and exit
        return

    # 2. Check gateway
    print("\n[GATEWAY] Checking OpenClaw gateway...")
    gateway = check_gateway()
    print(f"  {STATUS_ICONS.get(gateway[0], '?')} Gateway: {gateway[0]}")

    # 3. Check local model
    print("\n[LOCAL MODEL] Checking LM Studio...")
    local_model = check_local_model()
    print(f"  {STATUS_ICONS.get(local_model[0], '?')} LM Studio: {local_model[0]}"
          + (f" ({local_model[1]}ms)" if local_model[1] else ""))

    # 4. Check Telegram bots
    print("\n[TELEGRAM] Checking bots...")
    tg_bots = check_telegram_bots()
    for name, status, detail in tg_bots:
        print(f"  {STATUS_ICONS.get(status, '?')} {name}: {status} {detail}")

    # 5. Check cron jobs
    print("\n[CRON JOBS] Analyzing job health...")
    jobs = check_cron_jobs()
    active = [j for j in jobs if j["enabled"]]
    for j in active:
        icon = STATUS_ICONS.get(j["status"], "?")
        print(f"  {icon} {j['name']} [{j['provider']}] — {j['status']}"
              + (f" ({j['errors']} errors)" if j["errors"] else ""))

    # 6. Check external APIs
    print("\n[EXTERNAL] Checking data APIs...")
    ext_apis = check_external_apis()
    for name, status, latency in ext_apis:
        print(f"  {STATUS_ICONS.get(status, '?')} {name}: {status}"
              + (f" ({latency}ms)" if latency else ""))

    # 7. Auto-fix
    if args.fix:
        print("\n[AUTO-FIX] Checking for fixable issues...")
        fixes = auto_fix(provider_results, jobs)
        if fixes:
            for f in fixes:
                print(f"  > {f}")
        else:
            print("  No issues to fix.")

    # 8. Build and send dashboard
    dashboard = render_dashboard(provider_results, gateway, local_model, jobs, ext_apis, tg_bots)
    print(f"\n{'='*60}")
    # Print plain text version
    plain = dashboard.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "")
    print(plain)

    if not args.silent:
        notify(dashboard)
        print("\n[OK] Dashboard sent to owner via Telegram")

    # Save state
    state["last_full_run"] = datetime.now().isoformat()
    state["checks"].append({
        "ts": datetime.now().isoformat(),
        "providers": {p[0]: p[1] for p in provider_results},
        "gateway": gateway[0],
        "local_model": local_model[0],
        "active_jobs": len(active),
        "failing_jobs": len([j for j in active if j["status"] == "FAILING"]),
    })
    save_state(state)


if __name__ == "__main__":
    main()
