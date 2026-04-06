# Botwave

**AI agents for construction businesses.**

Botwave deploys a team of specialized AI agents on a contractor's business — answering their customers, generating quotes, tracking crews, and creating professional bid documents from job site photos. The owner interacts through whatever messaging platform they already use: WhatsApp, SMS, website chat, email, or phone.

Built by a plumber. For people like his dad.

## What it does

- **Customer agent** — Answers inquiries 24/7 on any channel. Captures leads. Books appointments.
- **Quoting agent** — Detects the service needed and calculates price using the contractor's actual labor rates, material markups, and profit margins.
- **Photo-to-bid agent** — Contractor sends a job site photo, gets a professional PDF estimate with itemized materials, labor, and signature block in 30 seconds.
- **Crew agent** — Clock in/out, payroll calculations, materials tracking, and change orders. All through text.

## Architecture

Botwave is a managed service built on [OpenClaw](https://github.com/openclaw/openclaw), the open-source AI agent framework. OpenClaw handles multi-channel message routing (WhatsApp, SMS, web, email, etc). Botwave adds trade-specific intelligence on top:

- **Trade profiles** — 5 trades built in (plumbing, electrical, HVAC, roofing, general contracting), each with service catalogs, pricing rules, and specialized system prompts.
- **Multi-tenant database** — Every customer's data is isolated. Tenant A cannot see Tenant B's data.
- **Structured takeoff engine** — Parses LLM output into typed material/labor line items, applies tenant-specific markups, and generates professional PDF bids.
- **Gatekeeper** — Subscription tier enforcement with rate limiting per feature.

AI inference is handled by [OpenRouter](https://openrouter.ai) (cloud API, ~$0.02/month per customer) with optional local Ollama fallback for development and testing.

## Pricing

| Plan | Price | For |
|------|-------|-----|
| Starter | $29/mo | Solo operator. 1 channel, 25 quotes/month, lead capture. |
| Pro | $79/mo | 3-8 person shop. All channels, unlimited quotes, photo-to-bid, crew tracking, VIP overhaul. |
| Business | $149/mo | 8-20 people. Everything unlimited + materials, change orders, priority support. |

All plans include AI. 14-day free trial. No contracts. Cancel anytime.

## Quick start

```bash
# 1. Clone the repo
git clone https://github.com/yourusername/botwave.git
cd botwave

# 2. Copy and configure environment
cp config/.env.example .env
# Edit .env with your OpenRouter API key and preferences

# 3. Start everything
chmod +x botwave-start.sh
./botwave-start.sh
```

The startup script detects your LLM backend (Ollama or OpenRouter), initializes the database, and launches the dashboard.

## Project structure

```
botwave/
├── src/
│   ├── core/
│   │   ├── database.py          # Multi-tenant SQLite with WAL mode
│   │   ├── schema_v2.py         # Construction tables
│   │   ├── construction_repos.py # Business logic repos
│   │   └── trade_profiles.py    # 5 trade profiles with service catalogs
│   ├── gatekeeper.py            # Subscription tier enforcement
│   ├── strategist.py            # Finding classification engine
│   ├── takeoff_engine.py        # Photo-to-bid pipeline
│   └── reports/
│       └── pdf_generator.py     # Professional PDF generation
├── dashboard/
│   ├── web_app_v2.py            # Secured Flask dashboard
│   └── templates/
├── config/
│   ├── subscription_tiers.json  # Pricing configuration
│   └── .env.example             # Environment template
├── tests/
│   └── test_core.py             # 40+ tests
├── website/                     # Landing page, pricing, onboarding
├── botwave-overhaul.ps1         # VIP system overhaul (Windows)
├── botwave-overhaul.py          # VIP system overhaul (cross-platform)
└── botwave-start.sh             # One-command startup
```

## VIP overhaul

The onboarding experience includes a full system audit and cleanup:

1. Organize scattered business files into clean folders
2. Clean temp files, caches, and bloatware
3. Security scan and protection verification
4. System profiling (CPU, RAM, GPU, disk, network, Windows status)
5. Smart recommendations (SSD upgrade, backup setup, etc.)
6. Professional HTML report auto-opened in browser

Run with `--dry-run` first to preview changes without modifying anything.

## Supported trades

| Trade | Services | Example |
|-------|----------|---------|
| Plumbing | 15 services | "My kitchen drain is clogged" → Drain Cleaning, $196-$468 |
| Electrical | 12 services | "I need a panel upgrade" → Panel Upgrade, $1,800-$3,500 |
| HVAC | 14 services | "AC isn't cooling" → AC Repair, $150-$650 |
| Roofing | 10 services | "My roof is leaking" → Leak Repair, $350-$1,200 |
| General | 8 services | "I need a kitchen remodel" → Kitchen Remodel, $15K-$50K |

Adding a new trade requires one Python dataclass in `trade_profiles.py`. No other code changes.

## Supported platforms

Botwave runs on any system that supports Python 3.9+ and OpenClaw:

- **Linux** (Ubuntu, Debian, Fedora, Arch)
- **macOS** (Intel and Apple Silicon)
- **Windows** (10/11)
- **Raspberry Pi** (4/5 with 4GB+ RAM)
- **Docker** (any platform)
- **Cloud VPS** (DigitalOcean, AWS, etc.)

Customers interact via any channel OpenClaw supports: WhatsApp, SMS, website chat, email, phone, Facebook Messenger, Signal, Discord, and more.

## License

Proprietary. All rights reserved. Contact support@botwave.ai for licensing inquiries.

## About

Botwave was built by a plumber who watched his dad lose customers because he couldn't answer the phone while he was on a job. Big tech isn't building for small trade businesses. So he did.

Not trying to be a unicorn. Trying to help tradespeople keep more of what they earn.

**botwave.ai** · support@botwave.ai
