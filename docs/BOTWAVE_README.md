# Botwave

**AI agents for construction businesses.**

Botwave deploys specialized AI agents that answer customer inquiries 24/7, generate instant quotes from photos, and book appointments — all through the channels contractors and their customers already use.

**Built on [OpenClaw](https://github.com/openclaw/openclaw) — the open-source AI agent framework.**

---

## The Problem

Plumbers, HVAC techs, and electricians lose **$86,000/year in missed calls**. When they're on a job, calls go to voicemail. 85% of those callers never call back — they call the next contractor on Google.

Big tech isn't building for small trade businesses. So we did.

---

## What Botwave Does

| Agent | What It Does | Example |
|-------|--------------|---------|
| **Customer Agent** | Answers inquiries 24/7 on any channel | "My kitchen sink is clogged" → instant response |
| **Quoting Agent** | Calculates price using your actual rates | Applies your labor, materials, markup, margin |
| **Photo-to-Bid Agent** | Generates professional PDF from job site photo | Upload photo → itemized estimate in 30 seconds |
| **Crew Agent** | Manages crew via text | Clock in/out, payroll, materials, change orders |

---

## Supported Channels (via OpenClaw)

Botwave connects to every major platform so you meet customers where they already are:

### Built-in Channels
| Channel | Best For |
|---------|----------|
| **SMS** | Universal — works on any phone, including flip phones |
| **Phone (Voice)** | Emergencies, urgent calls, older customers |
| **Telegram** | Automated quotes, tech-savvy users |
| **Discord** | Property managers, younger demographic |
| **Slack** | Commercial clients, property management firms |
| **Signal** | Privacy-conscious customers |
| **WhatsApp** | International customers, photo sharing |
| **Web Chat** | Leads from your website |
| **iMessage** | iPhone users (via OpenClaw integration) |

### Plugin Channels
- Matrix, Google Chat, Microsoft Teams, IRC, Zalo, Nostr, Tlon, Feishu

**Key point:** A 70-year-old customer can call by phone. A 35-year-old can text via SMS. Same AI, same pricing, same booking.

---

## Supported Trades

| Trade | Services | Example Quote |
|-------|----------|---------------|
| **Plumbing** | 15 services | Drain cleaning: $196–$468 |
| **Electrical** | 12 services | Panel upgrade: $1,800–$3,500 |
| **HVAC** | 14 services | AC repair: $150–$650 |
| **Roofing** | 10 services | Leak repair: $350–$1,200 |
| **General Contracting** | 8 services | Kitchen remodel: $15K–$50K |

Adding a new trade requires one Python dataclass. No other code changes.

---

## Pricing

| Plan | Price | For |
|------|-------|-----|
| **Starter** | $29/mo | Solo operator. 1 channel, 25 quotes/month, lead capture. |
| **Pro** | $79/mo | 3-8 person shop. All channels, unlimited quotes, photo-to-bid, crew tracking. |
| **Business** | $149/mo | 8-20 people. Everything unlimited + materials, change orders, priority support. |

**All plans include:**
- 14-day free trial
- No contracts
- Cancel anytime
- AI inference included

---

## VIP Onboarding Experience

We don't just send you a login. We onboard you properly.

### The 60-90 Minute Session

1. **System scan** — We analyze your machine first (dry run, changes nothing)
2. **Professional report** — HTML audit of your files, disk, security
3. **File organization** — We organize scattered business files into `C:\Business\`
4. **System cleanup** — Temp files, cache, startup optimization
5. **Bot demo** — We show it actually working with your own trade
6. **You approve everything** — Nothing changes without your OK

**Result:** You experience value before the AI even starts. The organized files alone are worth it.

See `docs/VIP_Experience_Runbook.md` for the full playbook.

---

## Quick Start

```bash
# 1. Clone
git clone https://github.com/yourusername/botwave.git
cd botwave

# 2. Configure
cp config/.env.example .env
# Edit with your OpenRouter API key (or use local Ollama)

# 3. Start
chmod +x botwave-start.sh
./botwave-start.sh
```

The startup script:
- Detects your LLM backend (Ollama or OpenRouter)
- Initializes the database
- Launches the dashboard
- Starts the bot (if token provided)

---

## Architecture

```
Customer (any channel)
    │
    ▼
┌─────────────────────────────────────────┐
│         OpenClaw Routing Layer          │
│  SMS │ Phone │ Telegram │ Discord │ ... │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│         Botwave Intelligence            │
│  Customer │ Quoting │ Photo-to-Bid     │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│         Output Layer                    │
│  PDF Estimates │ SMS │ Stripe Payments  │
└─────────────────────────────────────────┘
```

### Technical Stack

| Layer | Technology |
|-------|------------|
| AI Framework | [OpenClaw](https://github.com/openclaw/openclaw) |
| LLM Backend | OpenRouter (cloud) or Ollama/LM Studio (local) |
| Database | SQLite (WAL mode, multi-tenant) |
| Dashboard | Flask + SocketIO |
| Payments | Stripe |
| Secure Access | Tailscale (optional) |
| Deployment | Python 3.9+ / Docker |

### Supported Platforms

- Linux (Ubuntu, Debian, Fedora, Arch)
- macOS (Intel + Apple Silicon)
- Windows 10/11
- Raspberry Pi 4/5 (4GB+ RAM)
- Docker (any platform)
- Cloud VPS (DigitalOcean, AWS, etc.)

---

## Project Structure

```
botwave/
├── src/
│   ├── core/
│   │   ├── database.py          # Multi-tenant SQLite
│   │   ├── schema_v2.py         # Construction tables
│   │   ├── construction_repos.py # Business logic
│   │   └── trade_profiles.py    # 5 trade profiles
│   ├── gatekeeper.py            # Subscription enforcement
│   ├── strategist.py            # Finding classification
│   ├── takeoff_engine.py        # Photo-to-bid pipeline
│   └── reports/
│       └── pdf_generator.py     # PDF generation
├── dashboard/
│   ├── web_app_v2.py            # Secured dashboard
│   └── templates/
├── config/
│   ├── subscription_tiers.json  # Pricing config
│   └── .env.example             # Environment template
├── tests/
│   └── test_core.py             # 40+ tests
├── website/                     # Landing, pricing, onboarding
├── botwave-overhaul.ps1         # VIP overhaul (Windows)
├── botwave-overhaul.py          # VIP overhaul (cross-platform)
├── botwave-start.sh             # One-command startup
└── docs/
    ├── VIP_Experience_Runbook.md    # Onboarding playbook
    ├── Botwave_Partner_OnePager.pdf # Partner sales sheet
    └── Botwave_Pitch_Deck.pptx      # Investor deck
```

---

## Partner Program

Know IT service providers or MSPs? Every contractor they refer earns **20% recurring commission**.

- 10 Pro clients ($79/mo) = $158/mo passive income
- 25 Pro clients = $395/mo passive income
- 50 mixed clients = $1,000+/mo passive income

Partners get:
- Co-branded landing page
- Demo environment access
- Direct line to us
- Marketing materials

See `docs/Botwave_Partner_OnePager.pdf` for details.

---

## About

Botwave was built by a plumber who watched his dad lose customers because he couldn't answer the phone while on a job.

Not trying to be a unicorn. Trying to help tradespeople keep more of what they earn.

**botwave.ai** · support@botwave.ai

---

## License

Proprietary. All rights reserved.

---

## Resources

- [OpenClaw Documentation](https://docs.openclaw.ai/)
- [OpenClaw GitHub](https://github.com/openclaw/openclaw)
- [Channel Management](https://docs.openclaw.ai/cli/channels)
