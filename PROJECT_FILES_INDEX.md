# Botwave Project Files Index

**Generated:** April 6, 2026
**Location:** /home/gringo/botwave_organized/
**Purpose:** Master index of all Botwave project files

---

## Quick Reference

| Category | Files | Key Entry Points |
|----------|-------|------------------|
| **Documentation** | 25+ | `README.md`, `docs/DEVELOPER_BRIEF.md` |
| **Source Code** | 50+ | `src/agents/construction_master.py` |
| **Configuration** | 10+ | `config/ai_providers.yaml` |
| **Infrastructure** | 15+ | `infra/docker/docker-compose.yml` |
| **Scripts** | 20+ | `scripts/automation/scrypt_keeper_master.py` |
| **Frontend** | 8+ | `src/frontend/website/index.html` |

---

## Core Documentation

### Getting Started
- `README.md` - Main project overview
- `docs/SETUP_GUIDE.md` - Installation instructions
- `docs/specs/BUSINESS_PLAN.md` - Business model and revenue
- `CONSOLIDATION_PLAN.md` - Project consolidation status

### For Developers
- `docs/DEVELOPER_BRIEF.md` - Technical overview and build tasks
- `BOTWAVE_PROJECT_MANIFEST.md` - Complete file inventory
- `docs/specs/BOTWAVE_ARCHITECTURE.md` - System architecture
- `docs/specs/blueprint_vision_agent.md` - AI agent specification
- `docs/specs/OPENCLAW_CAPABILITIES.md` - AI provider integration

### Operations
- `docs/operations/OPS_RUNBOOK.md` - Deployment procedures
- `VIP_Experience_Runbook.md` - Premium support procedures

---

## Source Code

### Core Engine (`src/core/`)

| File | Purpose |
|------|---------|
| `construction_master.py` | Main construction bot with Telegram integration |
| `trade_profiles.py` | Trade-specific logic (plumbing, electrical, HVAC, roofing) |
| `database.py` | SQLite database layer |
| `schema_v2.py` | Database schema definitions |
| `takeoff_engine.py` | Material takeoff calculations |
| `gatekeeper.py` | Security and access control |
| `scrypt_keeper_*.py` | Automation scripts (5 modules) |
| `strategist.py` | Business strategy engine |

### Agents (`src/agents/`)

| File | Purpose |
|------|---------|
| `construction_master.py` | Multi-tenant Telegram bot |
| `telegram_bot.py` | Telegram integration layer |
| `captain/` | Fleet commander agent |
| `contentbot/` | Content generation agent |
| `ghost/` | Monitoring agent |
| `scribe/` | Documentation agent |
| `patcher/` | Auto-fix agent |
| `sentinel/` | Security agent |

### Frontend (`src/frontend/`)

| File | Purpose |
|------|---------|
| `website/index.html` | Landing page |
| `website/pricing.html` | Pricing tiers |
| `website/onboarding.html` | User onboarding |
| `dashboard/web_app.py` | Flask dashboard backend |
| `dashboard/templates/dashboard.html` | Dashboard UI |

---

## Configuration

### AI Providers (`config/`)

| File | Purpose |
|------|---------|
| `ai_providers.yaml` | Ollama, Groq, GitHub Models config |
| `trade_configs.yaml` | Trade-specific pricing and materials |
| `subscription_tiers.json` | SaaS pricing tiers |
| `status.json` | System status tracking |
| `.env.example` | Environment variable template |

### Infrastructure (`infra/`)

| File | Purpose |
|------|---------|
| `docker/docker-compose.yml` | Container orchestration |
| `systemd/mesh_watchdog.service` | System service definition |
| `security/falco/polyclaw_rules.yaml` | Security policies |
| `ansible/playbook.yml` | Deployment automation |

---

## Scripts and Automation

### Main Scripts (`scripts/automation/`)

| File | Purpose |
|------|---------|
| `scrypt_keeper_master.py` | Master orchestrator |
| `scrypt_keeper_api.py` | API endpoints |
| `scrypt_keeper_landing.py` | Landing page generator |
| `scrypt_keeper_pricing.py` | Pricing configuration |
| `scrypt_keeper_portal.py` | Customer portal |
| `scrypt_keeper_pdf.py` | PDF report generation |
| `botwave.py` | CLI tool for AI interaction |

### Operations (`scripts/ops/`)

| File | Purpose |
|------|---------|
| `migrate_botwave.sh` | Migration helper |
| `run.sh` | Startup script |
| `botwave_sweep.py` | System cleanup |
| `polyclaw_containment.sh` | Security containment |

### CLI Tools (`scripts/bin/`)

| File | Purpose |
|------|---------|
| `botwave-cli` | Main CLI interface |
| `botwave-agent` | Agent runner |
| `botwave-tui` | Text UI interface |
| `aider-audit` | Code auditing |
| `claude-local` | Local Claude wrapper |

---

## Documentation by Topic

### Architecture
- `docs/specs/BOTWAVE_ARCHITECTURE.md`
- `docs/from_master/BOTWAVE_ARCHITECTURE.md`
- `docs/from_master/MCP_INTEGRATION_SUMMARY.md`

### Security
- `docs/from_master/BOTWAVE_AUDIT.md`
- `docs/from_master/BOTWAVE_COMPLETE.md`
- `docs/specs/GuardDog_Audit_Package.docx`

### Business
- `docs/pitch/BOTWAVE_ONE_PAGER.md`
- `docs/pitch/proposal/EXECUTIVE-SUMMARY.md`
- `docs/pitch/proposal/PITCH-ENTERPRISE.md`
- `docs/pitch/proposal/PITCH-MIDMARKET.md`

### Guides
- `docs/guides/` (placeholder for future guides)
- `docs/BOTWAVE_USAGE_GUIDE.md`
- `docs/from_master/BOTWAVE_USAGE_GUIDE.md`

---

## Assets

| Directory | Contents |
|-----------|----------|
| `assets/decks/` | Pitch decks and PDFs |
| `assets/logos/` | Brand logos |
| `assets/screenshots/` | UI screenshots |
| `assets/botwave-avatar.svg` | Brand avatar |

---

## Testing

| File | Purpose |
|------|---------|
| `tests/test_core.py` | Core functionality tests |
| `.github/workflows/ci.yml` | CI/CD pipeline |
| `.github/workflows/deploy.yml` | GitHub Pages deployment |

---

## Key Integration Points

### For Blueprint Vision Agent
1. `src/agents/construction_master.py` - Add blueprint handler
2. `src/core/trade_profiles.py` - Add vision trade logic
3. `src/frontend/dashboard/web_app.py` - Add upload endpoint
4. `config/ai_providers.yaml` - Configure vision models

### For OpenClaw Integration
1. `src/core/openclaw_client.py` - Create client wrapper
2. `config/ai_providers.yaml` - Update provider chain
3. `docs/specs/OPENCLAW_CAPABILITIES.md` - Reference document

### For New Trade Types
1. `src/core/trade_profiles.py` - Add trade definition
2. `config/trade_configs.yaml` - Add pricing/materials
3. `src/agents/construction_master.py` - Add trade handler

---

## External References

| Resource | URL |
|----------|-----|
| GitHub Repository | https://github.com/LyferGang/LyferGang.github.io |
| Live Website | https://botwave.app |
| GitHub Pages | https://lyferGang.github.io |

---

## File Count Summary

| Category | Count |
|----------|-------|
| Python Files | 50+ |
| Markdown Docs | 25+ |
| HTML Templates | 10+ |
| Config Files | 10+ |
| Shell Scripts | 15+ |
| **Total** | **110+** |

---

**Last Updated:** April 6, 2026
**Maintained By:** Botwave Development Team
