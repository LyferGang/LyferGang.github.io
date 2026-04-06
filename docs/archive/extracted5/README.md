# Botwave — AI Automation for Service Businesses

**Version:** 1.0.0  
**License:** Proprietary  
**Platform:** Python 3.10+ / Docker

---

## What Is Botwave?

Botwave is a SaaS platform that gives plumbers, HVAC techs, electricians, and other service businesses an AI-powered customer service agent. It runs on Telegram, answers customer inquiries 24/7, generates instant quotes, books appointments, and collects payments via Stripe — all without the business owner lifting a finger.

## Key Features

- **AI Chat Agent** — Telegram bot powered by local LLM handles customer conversations, captures leads, and routes emergencies
- **Instant Quoting** — AI generates accurate service quotes based on configurable pricing rules
- **Smart Scheduling** — Customers self-book appointments with conflict detection and reminders
- **Stripe Payments** — Collect deposits and payments directly through the bot
- **Customer Portal** — Web-based portal for customers to view quotes, appointments, and history
- **Client Onboarding** — Multi-step intake form with digital signature and agreement generation
- **Live Dashboard** — Real-time view of leads, quotes, appointments, and revenue metrics
- **Subscription Enforcement** — Gatekeeper module manages tiered licensing (Starter/Professional/Enterprise)
- **PDF Reports** — Generate professional service reports, analytics, and audit documents
- **Data Privacy** — Runs on local LLM (LM Studio) — no customer data leaves your network

## Architecture

```
Customer (Telegram)
    │
    ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Telegram    │────▶│  Flask API   │────▶│   SQLite     │
│  Bot Agent   │     │  Dashboard   │     │   Database   │
└──────────────┘     └──────┬───────┘     └──────────────┘
                            │
                    ┌───────┴───────┐
                    │               │
               ┌────▼────┐   ┌─────▼─────┐
               │  Stripe │   │ Local LLM │
               │ Payments│   │ (LM Studio)│
               └─────────┘   └───────────┘
```

## Quick Start

```bash
# 1. Clone and install
git clone <repo-url>
cd botwave
pip install -r requirements.txt

# 2. Configure
cp config/.env.example .env
# Edit .env with your Telegram token, Stripe keys, etc.

# 3. Start services
python dashboard/web_app.py &     # Web dashboard (port 5000)
python botwave_plumbing_bot.py &  # Customer-facing Telegram bot

# 4. Verify
curl http://localhost:5000/health
```

## Project Structure

```
botwave/
├── config/
│   └── .env.example              # Configuration template
├── dashboard/
│   └── web_app.py                # Flask dashboard + API
├── website/
│   ├── index.html                # Marketing landing page
│   ├── pricing.html              # Pricing + Stripe checkout
│   ├── onboarding.html           # Client intake form
│   └── onboarding_status.html    # Application tracking
├── src/
│   ├── gatekeeper.py             # Subscription enforcement
│   ├── strategist.py             # Trade-agnostic finding analyzer
│   ├── chat_agent.py             # LLM chat interface
│   └── database.py               # Database models
├── docker/
│   └── docker-compose.yml        # Multi-container deployment
├── docs/
│   ├── SETUP_GUIDE.md            # Deployment instructions
│   ├── API_REFERENCE.md          # REST API documentation
│   └── BUSINESS_PLAN.md          # Business model & projections
├── scripts/
│   └── scrypt_keeper_master.py   # Orchestration system
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## Subscription Tiers

| Plan | Price | Features |
|------|-------|----------|
| **Starter** | $299/mo | AI Chat Bot, Lead Capture, Automated Quotes, Monthly Reports |
| **Professional** | $499/mo | + Customer Portal, PDF Reports, Priority Support, Integrations |
| **Enterprise** | $1,499/mo | + Unlimited Agents, White-Label, Custom AI, SLA Guarantee |

All plans include a 14-day free trial.

## Deployment Options

### Local Development
```bash
python dashboard/web_app.py &
python botwave_plumbing_bot.py &
```

### Docker
```bash
docker-compose up -d
```

### Production (Gunicorn + Nginx)
```bash
gunicorn -w 4 -b 0.0.0.0:5000 dashboard.web_app:app
```

## Security

- All secrets externalized to `.env` (never committed)
- Gatekeeper module enforces subscription tiers with rate limiting
- Webhook secret validation on all inbound webhooks
- API key authentication on dashboard endpoints
- Local LLM ensures customer data never leaves the network

## Support

- Documentation: See `docs/` directory
- Email: support@botwave.ai
- Telegram: @BotWaveBusinessBot

---

**Botwave Inc.** — AI Automation for Service Businesses
