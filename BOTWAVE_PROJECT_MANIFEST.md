# Botwave Project Manifest

Complete inventory of all organized files and their purposes.

Generated: April 2026

## Core Files

### Engine & Orchestration (src/core/)
| File | Purpose |
|------|---------|
| `botwave_engine.py` | Main orchestrator and dispatcher (THE MANIFOLD) |
| `botwave_orchestrator.py` | Task assignment with subscription pressure checking |
| `gatekeeper.py` | Subscription tier validation and rate limiting |
| `strategist.py` | Trade-agnostic analyst that classifies findings |
| `chat_agent.py` | Customer-facing chat agent |
| `init_jps.py` | JPS (AI phone system) integration |
| `mesh_watchdog_metrics.py` | Network monitoring metrics collector |

### Specialized Bots (src/bots/)
| File | Purpose |
|------|---------|
| `botwave_plumbing_bot.py` | Plumbing-specific AI bot |
| `botwave_personal_bot.py` | Personal automation bot |
| `botwave_public_demo_bot.py` | Public demonstration bot |
| `botwave_system_cleaner.py` | System maintenance and cleanup |
| `plumbing_telegram_bot.py` | Telegram integration for plumbing |
| `demo_telegram_bot.py` | Demo Telegram bot |

### Agents (src/agents/)
| Agent | Purpose |
|-------|---------|
| `captain/` | Main coordination agent |
| `patcher/` | Maintenance and update agent |
| `ghost/` | Security and deletion agent |
| `scribe/` | Documentation agent |
| `contentbot/` | Content creation agent |
| `sentinel/` | Monitoring and alerting agent |

### Frontend (src/frontend/)
| File/Folder | Purpose |
|-------------|---------|
| `website/` | Marketing website (HTML) |
| `dashboard/` | Admin dashboard (web_app.py, web_app_v2.py) |
| `templates/` | HTML templates |
| `Botwave_GuardDog_Website.html` | GuardDog security website |

### MCP Server (src/mcp/)
| File | Purpose |
|------|---------|
| `botwave-mcp-server.py` | MCP (Model Context Protocol) server |

## Configuration (config/)

### Credentials (config/credentials/)
| File | Purpose |
|------|---------|
| `botwave1904 gmail com.txt` | Botwave email credentials |
| `.env.example` | Environment template |

### Polyclaw Security (config/polyclaw/)
| File | Purpose |
|------|---------|
| `polyclaw.config.json` | Main Polyclaw configuration |
| `siphoner_manifest.json` | OSINT analysis agent manifest |
| `guarddog_manifest.json` | Network watchdog manifest |

### Other Configs
| File | Purpose |
|------|---------|
| `trade_configs.yaml` | Per-trade configuration |
| `subscription_tiers.json` | Pricing tiers (Apprentice/Journeyman/Master) |
| `botwave-printer.json` | Printer configuration |

## Scripts

### Deployment (scripts/deploy/)
| File | Purpose |
|------|---------|
| `botwave_deploy_final1.sh` | Primary deployment script |
| `botwave_deploy_final2.sh` | Mesh watchdog deployment |

### Setup (scripts/setup/)
| File | Purpose |
|------|---------|
| `install_botwave_openclaw.sh` | OpenClaw installation |
| `setup.sh` | One-command setup (generated) |

### Automation (scripts/automation/)
| File | Purpose |
|------|---------|
| `scrypt_keeper_*.py` | Scrypt Keeper automation suite |
| `botwave-overhaul.py` | System overhaul automation |
| `botwave.py` | General automation |

### Operations (scripts/ops/)
| File | Purpose |
|------|---------|
| `run_tasks.py` | Task runner |
| `botwave-start.sh` | Quick start script |
| `VIP_Experience_Runbook.md` | VIP onboarding guide |

## Documentation (docs/)

### Pitch Materials (docs/pitch/)
| File | Purpose |
|------|---------|
| `BOTWAVE_MASTER_COMPILATION.md` | OpenClaw integration playbook |
| `BOTWAVE_ONE_PAGER.md` | Quick pitch summary |
| `proposal/` | Pitch proposals (DIY, Enterprise, Midmarket) |
| `EXECUTIVE-SUMMARY.md` | Executive overview |

### Specifications (docs/specs/)
| File | Purpose |
|------|---------|
| `BOTWAVE_STATUS.md` | Current platform status |
| `BOTWAVE_USAGE_GUIDE.md` | How to use Botwave |
| `BUSINESS_PLAN.md` | Complete business plan |
| `SETUP_GUIDE.md` | Installation guide |
| `GuardDog_Audit_Package.docx` | Security audit documentation |

### Operations (docs/operations/)
| File | Purpose |
|------|---------|
| `OPS_RUNBOOK.md` | Operations manual |
| `README_FOR_REVIEWER.md` | Reviewer guidelines |
| `VIP_Experience_Runbook.md` | VIP customer onboarding |

### Archive (docs/archive/)
Contains historical materials:
- `extracted3/` - Enterprise upgrade files
- `extracted4/` - Takeoff engine
- `extracted5/` - Construction platform
- `extracted7/` - Enterprise release
- Various `.zip` archives

## Assets (assets/)

### Decks (assets/decks/)
| File | Purpose |
|------|---------|
| `Botwave_Pitch_Deck.pptx` | Main investor pitch deck |
| `Botwave_Enterprise_Roadmap.docx` | Enterprise roadmap |
| `1-Sales-Materials/` | Sales collateral |

## Infrastructure (infra/)

### Docker (infra/docker/)
| File | Purpose |
|------|---------|
| `docker-compose.yml` | Container orchestration |

### Systemd (infra/systemd/)
| File | Purpose |
|------|---------|
| `mesh_watchdog.service` | Network monitoring service |
| `polyclaw-containment.service` | Security containment |

### Security (infra/security/)
| Component | Purpose |
|-----------|---------|
| `GuardDog/` | Network watchdog |
| `Polyclaw/` | Security containment |
| `Siphoner/` | OSINT analysis |

### Ansible (infra/ansible/)
| File | Purpose |
|------|---------|
| `playbook.yml` | Server provisioning |

## Source References (docs/source-reference/)

### Bot Personas
| File | Purpose |
|------|---------|
| `captain-SOUL.md` | Captain agent definition |
| `patcher/` | Patcher reports |
| `ghost-SOUL.md` | Ghost agent definition |
| `scribe-SOUL.md` | Scribe agent definition |
| `contentbot-SOUL.md` | ContentBot definition |

### Scripts
Various deployment and maintenance scripts.

## GitHub Workflows (.github*/)
Multiple versions from different sources:
- `.github_final1/` - CI/CD workflows
- `.github_final2/` - Alternative CI/CD
- `.github_master/` - Original workflows

## Tests (tests/)
| File | Purpose |
|------|---------|
| `test_core.py` | Core functionality tests |
| `test_manifest.py` | Manifest validation |
| `test_manifest_schema.py` | Schema validation |

## Total File Count

- Core Python files: 20+
- Agent definitions: 6+
- Documentation files: 30+
- Configuration files: 15+
- Scripts: 25+
- Archive materials: 100+

## Notes

- All original files preserved in their source locations
- This organization prioritizes the newest material from `botwave copilot/`
- Credentials are stored in `config/credentials/` - KEEP SECURE
- See `CONSOLIDATION_PLAN.md` for full source mapping
