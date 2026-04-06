# Botwave OpenClaw — Debug Log Summary
**Generated**: 2026-03-08 | **Status**: RUNNING ✅

---

## Services Running

| Service | Port | Status |
|---------|------|--------|
| Ollama | 11434 | ✅ Running |
| OpenClaw Gateway | 18789 | ✅ Running |
| Telegram Bot | @Boti1904_bot | ✅ Connected |
| Discord | 1904bot | ⚠️ Needs intents fix |

---

## Gateway Info

- **WebSocket**: ws://127.0.0.1:18789
- **Browser UI**: http://127.0.0.1:18791/
- **Auth Token**: 27e4565554a9fdcb43d3e819f9e1153f833cd9caefdb1ed7

---

## Config Locations

- Main: `~/.openclaw/openclaw.json`
- Models: `~/.openclaw/agents/main/agent/models.json`
- Keys: `~/.apiconfig/botwave.env`
- Skills: `~/.openclaw/workspace/skills/`

---

## Providers Active

| Provider | Model | Status |
|----------|-------|--------|
| Ollama | localhost:11434 | ✅ Primary |
| OpenRouter | deepseek-chat | ✅ |
| Groq | llama-3.3-70b-versatile | ✅ |
| xAI | grok-3, grok-2 | ✅ |
| Google | gemini-2.0-flash | ✅ |

---

## Telegram Bots (8)

- @Boti1904_bot (primary)
- @CaptainObvious_bot
- @paperchaserSGK_bot
- @jobsiteSGK_bot
- @banksySGK_bot
- @moneymakingmitch1904_bot
- @Deth1_bot
- User ID: 8711428786

---

## Quick Commands

```bash
# Start forge
1904claw

# Stop
openclaw gateway stop

# View logs
tail -f /tmp/openclaw/openclaw-2026-03-08.log
```

---

## Known Issues

1. **Discord** — Need to enable "Message Content Intent" in Discord Dev Portal
2. **Logs** — Earlier entries show "Missing config" errors (FIXED: added gateway.mode=local to config)

---

## Files Created

- `~/Desktop/botwave-poor-mans-forge.md` — Full cheat sheet
- `~/Desktop/botwave-project-summary.md` — Mentor summary
- `~/.openclaw/workspace/skills/CRITIQUE-KEEPER.md` — Skill
- `~/botwave/start-forge.sh` — Startup script
- `~/.apiconfig/botwave.env` — Environment variables
