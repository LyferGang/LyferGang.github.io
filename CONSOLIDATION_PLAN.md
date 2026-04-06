# Botwave Consolidation Plan

## Source Locations Analyzed
1. /home/gringo/Documents/BOTWAVE/ (main repo)
2. /home/gringo/Documents/Botwave V1.0/
3. /home/gringo/Documents/botwave copilot/ (engine, orchestrator, finals)
4. /home/gringo/Documents/final1/ (deploy, GuardDog website)
5. /home/gringo/Documents/final2/ (deploy, mesh watchdog)
6. /home/gringo/Documents/gitty/ (Complete Bundle, Sales Materials)
7. /home/gringo/Documents/poly/ (Siphoner Enforcer - security)
8. /home/gringo/Documents/poly1/ (GuardDog Mesh Watchdog)
9. /home/gringo/Documents/uppy/ (mesh watchdog)
10. /home/gringo/Documents/uppy2/
11. /home/gringo/Documents/new/ (Polyclaw services)
12. /home/gringo/Documents/new git/ (Polyclaw configs)
13. /home/gringo/Documents/notes/ (credentials)
14. /home/gringo/Projects/projects/BOTWAVE.APP/ (Agents: captain, patcher, ghost, scribe)
15. /home/gringo/Projects/botwave/ (Agent definitions)
16. /home/gringo/dev/botwave-master/ (Master repo with all bots)
17. Scattered: Desktop/.archive/, bin/automation/, botwave_guarddog/

## Target Structure
botwave_organized/
├── src/
│   ├── core/           # engine, orchestrator, gatekeeper, strategist
│   ├── bots/           # plumbing, personal, public_demo, system_cleaner
│   ├── agents/         # captain, patcher, ghost, scribe, contentbot, sentinel
│   ├── frontend/       # websites, dashboard
│   ├── scraper/        # botwave_scraper
│   ├── mcp/            # MCP server
│   └── backend/        # API files
├── docs/
│   ├── pitch/          # pitch decks, proposals
│   ├── specs/          # architecture, status, usage guides
│   ├── guides/         # setup guides
│   ├── operations/     # runbooks
│   └── archive/        # extracted archives
├── config/
│   ├── credentials/    # env files, tokens (SECURE)
│   ├── tailscale/      # Tailscale configs
│   ├── cloudflare/     # Cloudflare configs
│   ├── github/         # GitHub workflows
│   ├── ollama/         # Ollama configs
│   └── polyclaw/       # Polyclaw configs
├── scripts/
│   ├── deploy/         # deploy.sh variants
│   ├── setup/          # installation scripts
│   ├── automation/     # overhaul scripts
│   └── ops/            # operations scripts
├── assets/
│   ├── logos/
│   ├── decks/          # pitch decks
│   └── screenshots/
├── infra/
│   ├── docker/
│   ├── systemd/        # service files
│   ├── distributed/    # laptop/desktop/cloud
│   └── security/       # GuardDog, Polyclaw
└── README.md

## Key Components Found

### Core Platform
- botwave_engine.py (copilot + master)
- botwave_orchestrator.py
- gatekeeper.py
- strategist.py

### Specialized Bots
- botwave_plumbing_bot.py (master)
- botwave_personal_bot.py (master)
- botwave_public_demo_bot.py (master)
- botwave_system_cleaner.py (master)
- init_jps.py (JPS integration)

### Agents (BOTWAVE.APP)
- captain - main agent
- patcher - maintenance
- ghost - security/deletion
- scribe - documentation
- contentbot - content creation
- sentinel - monitoring

### Security/Tools
- GuardDog (Mesh Watchdog)
- Polyclaw (containment system)
- Siphoner (OSINT analysis)

### Deployment
- Multiple deploy scripts (final1, final2, extracted7)
- Docker configs
- Systemd services
- GitHub Actions workflows

### Documentation
- Pitch decks (.pptx)
- Enterprise Roadmap
- Architecture docs
- Usage guides
- Master compilation (OpenClaw integration)
