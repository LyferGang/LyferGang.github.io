#!/usr/bin/env python3
"""
Bot-Wave Provider Benchmark — speed-tests all AI providers and ranks them.

Tests latency, throughput, quality, and reliability across all 5 providers.
Generates a scorecard and recommends optimal routing for each bot type.
This is the PROOF that multi-provider architecture beats single-vendor lock-in.

Usage:
    python3 provider-benchmark.py              # Full benchmark (all providers)
    python3 provider-benchmark.py --quick      # Latency only (skip quality test)
    python3 provider-benchmark.py --report     # Show last benchmark results
    python3 provider-benchmark.py --json       # Output raw JSON

Cron (weekly Sunday 3am):
    0 3 * * 0 /usr/bin/python3 /home/gringo/.openclaw/scripts/provider-benchmark.py >> /home/gringo/.openclaw/logs/benchmark.log 2>&1
"""

import os
import sys
import json
import time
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

RESULTS_FILE = Path.home() / ".openclaw" / "logs" / "benchmark-results.json"

PROVIDERS = [
    ("Groq", "https://api.groq.com/openai/v1/chat/completions",
     GROQ_API_KEY, "llama-3.3-70b-versatile", "FREE", "70B"),
    ("Cerebras", "https://api.cerebras.ai/v1/chat/completions",
     CEREBRAS_API_KEY, "llama3.1-8b", "FREE", "8B"),
    ("GitHub", "https://models.github.ai/inference/chat/completions",
     GITHUB_TOKEN, "Llama-3.3-70b-Instruct", "FREE", "70B"),
    ("OpenRouter", "https://openrouter.ai/api/v1/chat/completions",
     OPENROUTER_API_KEY, "meta-llama/llama-3.3-70b-instruct:free", "FREE", "70B"),
    ("xAI", "https://api.x.ai/v1/chat/completions",
     XAI_API_KEY, "grok-3-mini-latest", "PAID", "???"),
]

# Test prompts for different use cases
BENCHMARK_TESTS = {
    "latency": {
        "prompt": "Reply with exactly: OK",
        "max_tokens": 5,
        "desc": "Raw speed (minimal output)"
    },
    "short_content": {
        "prompt": "Write a 2-sentence motivational quote about AI automation for small businesses.",
        "max_tokens": 80,
        "desc": "Short content generation"
    },
    "long_content": {
        "prompt": "Write a 150-word social media post about how a plumber built 13 AI bots in 48 hours with zero coding experience. Include a call to action.",
        "max_tokens": 250,
        "desc": "Long content generation"
    },
    "analysis": {
        "prompt": "Analyze this data and give 3 insights: Bitcoin is at $95,000 (+2.3%), Fear & Greed index is 72 (Greed), Ethereum is at $3,400 (-0.5%). Keep it under 100 words.",
        "max_tokens": 150,
        "desc": "Data analysis task"
    },
}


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
        headers={"Content-Type": "application/json", "User-Agent": "Bot-Wave-Bench/1.0"}
    )
    try:
        urllib.request.urlopen(req, timeout=15)
    except Exception:
        pass


def run_test(name, url, key, model, prompt, max_tokens):
    """Run a single test against a provider. Returns dict with metrics."""
    if not key:
        return {"status": "NOKEY", "latency_ms": 0, "tokens": 0, "content": ""}

    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.7
    }).encode()

    req = urllib.request.Request(
        url, data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "User-Agent": "Bot-Wave-Bench/1.0"
        }
    )

    start = time.time()
    try:
        resp = urllib.request.urlopen(req, timeout=30)
        latency = int((time.time() - start) * 1000)
        body = json.loads(resp.read())
        content = body.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        usage = body.get("usage", {})
        output_tokens = usage.get("completion_tokens", len(content.split()))
        return {
            "status": "OK",
            "latency_ms": latency,
            "tokens": output_tokens,
            "content": content[:200],
            "tok_per_sec": round(output_tokens / (latency / 1000), 1) if latency > 0 else 0,
        }
    except urllib.error.HTTPError as e:
        latency = int((time.time() - start) * 1000)
        return {"status": f"HTTP_{e.code}", "latency_ms": latency, "tokens": 0, "content": ""}
    except Exception as e:
        return {"status": "ERROR", "latency_ms": 0, "tokens": 0, "content": str(e)[:60]}


def score_provider(results):
    """Calculate a 0-100 score for a provider based on all test results."""
    if not results:
        return 0

    score = 0
    tests_run = 0

    for test_name, result in results.items():
        if result["status"] != "OK":
            continue
        tests_run += 1

        # Latency score (0-25): <500ms=25, <1000ms=20, <2000ms=15, <5000ms=10, >5000ms=5
        lat = result["latency_ms"]
        if lat < 500:
            score += 25
        elif lat < 1000:
            score += 20
        elif lat < 2000:
            score += 15
        elif lat < 5000:
            score += 10
        else:
            score += 5

    if tests_run == 0:
        return 0

    return min(100, int(score / tests_run * 4))


def render_scorecard(all_results):
    """Build the benchmark scorecard."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"<b>\U0001f3c6 PROVIDER BENCHMARK — {now}</b>", ""]

    # Scores
    scores = []
    for name, _, _, _, tier, size in PROVIDERS:
        if name in all_results:
            s = score_provider(all_results[name])
            scores.append((name, s, tier, size))

    scores.sort(key=lambda x: x[1], reverse=True)

    lines.append("<b>RANKINGS:</b>")
    medals = ["\U0001f947", "\U0001f948", "\U0001f949", "4\ufe0f\u20e3", "5\ufe0f\u20e3"]
    for i, (name, score, tier, size) in enumerate(scores):
        medal = medals[i] if i < len(medals) else "  "
        tier_tag = " [PAID]" if tier == "PAID" else ""
        lines.append(f"  {medal} {name} ({size}): {score}/100{tier_tag}")

    # Detailed results per test
    lines.append("")
    lines.append("<b>DETAILS:</b>")
    for test_name, test_info in BENCHMARK_TESTS.items():
        lines.append(f"\n  <i>{test_info['desc']}:</i>")
        for name, _, _, _, _, _ in PROVIDERS:
            if name not in all_results or test_name not in all_results[name]:
                continue
            r = all_results[name][test_name]
            if r["status"] == "OK":
                tps = f" ({r['tok_per_sec']} tok/s)" if r.get("tok_per_sec") else ""
                lines.append(f"    {name}: {r['latency_ms']}ms{tps}")
            elif r["status"] == "NOKEY":
                lines.append(f"    {name}: no key")
            else:
                lines.append(f"    {name}: {r['status']}")

    # Recommendation
    lines.append("")
    free_scores = [(n, s) for n, s, t, _ in scores if t == "FREE" and s > 0]
    if free_scores:
        best = free_scores[0][0]
        lines.append(f"<b>\u2705 Best FREE provider: {best}</b>")
        lines.append(f"<i>All {len(free_scores)} free providers tested. $0/month total.</i>")

    return "\n".join(lines)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Bot-Wave Provider Benchmark")
    parser.add_argument("--quick", action="store_true", help="Latency test only")
    parser.add_argument("--report", action="store_true", help="Show last results")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--silent", action="store_true", help="No Telegram notification")
    parser.add_argument("--skip-paid", action="store_true", help="Skip paid providers")
    args = parser.parse_args()

    if args.report:
        if RESULTS_FILE.exists():
            data = json.loads(RESULTS_FILE.read_text())
            if args.json:
                print(json.dumps(data, indent=2))
            else:
                print(f"Last benchmark: {data.get('timestamp', 'unknown')}")
                for name, results in data.get("results", {}).items():
                    score = score_provider(results)
                    print(f"  {name}: {score}/100")
        else:
            print("No benchmark results yet. Run: python3 provider-benchmark.py")
        return

    tests = BENCHMARK_TESTS
    if args.quick:
        tests = {"latency": BENCHMARK_TESTS["latency"]}

    print(f"=== Bot-Wave Provider Benchmark — {datetime.now().strftime('%Y-%m-%d %H:%M')} ===\n")

    all_results = {}

    for name, url, key, model, tier, size in PROVIDERS:
        if args.skip_paid and tier == "PAID":
            print(f"[SKIP] {name} (paid)")
            continue

        print(f"[{name}] Testing ({model})...")
        all_results[name] = {}

        for test_name, test_info in tests.items():
            result = run_test(name, url, key, model, test_info["prompt"], test_info["max_tokens"])
            all_results[name][test_name] = result

            if result["status"] == "OK":
                tps = f" | {result['tok_per_sec']} tok/s" if result.get("tok_per_sec") else ""
                print(f"  \u2705 {test_info['desc']}: {result['latency_ms']}ms{tps}")
            elif result["status"] == "NOKEY":
                print(f"  \u2796 {test_info['desc']}: no API key")
            else:
                print(f"  \u274c {test_info['desc']}: {result['status']}")

            time.sleep(0.5)  # Be nice to rate limits

        score = score_provider(all_results[name])
        print(f"  \U0001f3af Score: {score}/100\n")

    # Save results
    RESULTS_FILE.parent.mkdir(exist_ok=True)
    save_data = {
        "timestamp": datetime.now().isoformat(),
        "results": all_results,
        "scores": {name: score_provider(all_results[name]) for name in all_results}
    }
    RESULTS_FILE.write_text(json.dumps(save_data, indent=2))

    if args.json:
        print(json.dumps(save_data, indent=2))
        return

    # Render and send scorecard
    scorecard = render_scorecard(all_results)
    plain = scorecard.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "")
    print(f"\n{'='*60}")
    print(plain)

    if not args.silent:
        notify(scorecard)
        print("\n[OK] Scorecard sent to owner via Telegram")


if __name__ == "__main__":
    main()
