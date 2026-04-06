# Botwave Platform

**AI-powered customer communication platform for trade businesses**

Built for baby boomer contractors who are losing $86,000/year in missed calls.

## What is Botwave?

Botwave answers calls 24/7 for plumbers, HVAC techs, electricians, roofers, and general contractors. It speaks trade — knows the difference between a drain cleaning and a slab leak. It quotes the right price using the contractor's actual rates. And it books the appointment.

**Built by a plumber. For people like his dad.**

## Quick Start

```bash
# Set your trade
export BOTWAVE_TRADE=plumbing_v1

# Run the engine
python src/core/botwave_engine.py

# Or use the setup script
./scripts/setup/setup.sh
```

## Architecture

```
Customer (any channel)
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│                    OPENCLAW ROUTING LAYER                   │
│  WhatsApp │ SMS │ Web │ Email │ Phone │ Messenger │ Discord │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│                    BOTWAVE INTELLIGENCE                     │
├─────────────┬─────────────┬─────────────┬─────────────────┤
│  Customer   │  Quoting    │  Photo-to-  │  Crew           │
│  Agent      │  Agent      │  Bid Agent  │  Agent          │
│             │             │             │                 │
│  • Answers  │  • Detects  │  • Image    │  • Clock in/out │
│  • Captures │    service  │    analysis │  • Payroll calc │
│  • Books    │  • Applies  │  • Material │  • Materials    │
│  • Quotes   │    rates    │    takeoff  │    tracking     │
└─────────────┴─────────────┴─────────────┴─────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│                    OUTPUT LAYER                             │
│  PDF Estimates │ SMS Confirmations │ Stripe Payments       │
└─────────────────────────────────────────────────────────────┘
```

## Directory Structure

```
botwave_organized/
├── src/
│   ├── core/           # Engine, orchestrator, gatekeeper, strategist
│   ├── bots/           # Specialized bots (plumbing, personal, demo, etc.)
│   ├── agents/         # AI agents (captain, patcher, ghost, scribe, etc.)
│   ├── frontend/       # Web UI, dashboard, websites
│   ├── backend/        # API endpoints
│   ├── mcp/            # MCP server integration
│   └── scraper/        # Web scraping tools
├── docs/
│   ├── pitch/          # Pitch decks, proposals, one-pagers
│   ├── specs/          # Architecture docs, status, guides
│   ├── guides/         # Setup and usage guides
│   ├── operations/     # Runbooks, deploy guides
│   └── archive/        # Historical materials, extracted zips
├── config/
│   ├── credentials/    # Tokens, env files (keep secure!)
│   ├── tailscale/      # Tailscale mesh configs
│   ├── cloudflare/     # Cloudflare settings
│   ├── github/         # GitHub workflows
│   ├── ollama/         # Ollama LLM configs
│   └── polyclaw/       # Security containment configs
├── scripts/
│   ├── deploy/         # Deployment scripts
│   ├── setup/          # Installation and setup
│   ├── automation/     # Automation tools (Scrypt Keeper)
│   └── ops/            # Operations scripts
├── assets/
│   ├── logos/          # Brand assets
│   ├── decks/          # Presentations
│   └── screenshots/    # UI screenshots
└── infra/
    ├── docker/         # Docker configs
    ├── systemd/        # System services
    ├── distributed/    # Laptop ↔ Desktop GPU ↔ Cloud docs
    └── security/       # GuardDog, Polyclaw security
```

## Supported Trades

| Trade | Services | Example | Price Range |
|-------|----------|---------|-------------|
| **Plumbing** | 15 services | "Kitchen drain clogged" → Drain Cleaning | $196-$468 |
| **Electrical** | 12 services | "Need panel upgrade" → Panel Upgrade | $1,800-$3,500 |
| **HVAC** | 14 services | "AC not cooling" → AC Repair | $150-$650 |
| **Roofing** | 10 services | "Roof is leaking" → Leak Repair | $350-$1,200 |
| **General** | 8 services | "Kitchen remodel" → Kitchen Remodel | $15K-$50K |

## Key Components

### Core Platform
- **botwave_engine.py** - Main orchestrator and dispatcher
- **gatekeeper.py** - Subscription tier validation
- **orchestrator.py** - Task assignment with pressure checking
- **strategist.py** - Trade-agnostic analyst for findings

### Specialized Bots
- **botwave_plumbing_bot.py** - Plumbing-specific AI
- **botwave_personal_bot.py** - Personal use bot
- **botwave_public_demo_bot.py** - Public demonstration
- **botwave_system_cleaner.py** - System maintenance

### Agents (BOTWAVE.APP)
- **captain** - Main coordination agent
- **patcher** - Maintenance and updates
- **ghost** - Security/deletion
- **scribe** - Documentation
- **contentbot** - Content creation
- **sentinel** - Monitoring

### Security
- **GuardDog** - Mesh watchdog for network monitoring
- **Polyclaw** - Containment and security system
- **Siphoner** - OSINT analysis for attack surface mapping

## Deployment

See [scripts/deploy/](scripts/deploy/) for deployment options:
- `botwave_deploy_final1.sh` - Primary deployment
- `botwave_deploy_final2.sh` - Mesh watchdog deployment

## Configuration

Trade configs in [config/](config/):
- `trade_configs.yaml` - Per-trade settings
- `subscription_tiers.json` - Pricing tiers

## Documentation

- [docs/specs/BOTWAVE_STATUS.md](docs/specs/BOTWAVE_STATUS.md) - Current status
- [docs/specs/BOTWAVE_USAGE_GUIDE.md](docs/specs/BOTWAVE_USAGE_GUIDE.md) - Usage guide
- [docs/specs/BUSINESS_PLAN.md](docs/specs/BUSINESS_PLAN.md) - Business plan
- [docs/operations/OPS_RUNBOOK.md](docs/operations/OPS_RUNBOOK.md) - Operations runbook

## Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run tests
python -m pytest tests/

# Start the engine
python src/core/botwave_engine.py
```

## License

Proprietary - Botwave.ai

---

**For support:** See [SETUP_GUIDE.md](docs/specs/SETUP_GUIDE.md) or contact Botwave support.
