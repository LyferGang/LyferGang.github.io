#!/bin/bash
set -e
echo "=== PHASE 1: GATEWAY CONFIG OVERHAUL ==="

# ---- STOP GATEWAY ----
echo "--- Stopping gateway ---"
systemctl --user stop openclaw-gateway 2>/dev/null && echo "  Stopped" || echo "  Already stopped"
sleep 1

# ---- FIX OPENCLAW.JSON ----
echo ""
echo "--- Applying config fixes ---"
python3 << 'PYFIX'
import json

with open("/home/gringo/.openclaw/openclaw.json") as f:
    config = json.load(f)

changes = []

# 1. Fix Dick Tracy model — reasoning=false (suppresses think tags)
for p in config["models"]["providers"].values():
    for m in p.get("models", []):
        if "qwen3-8b" in m.get("id","") and "josiefied" in m.get("id",""):
            if m.get("reasoning") != False:
                m["reasoning"] = False
                changes.append("Dick Tracy reasoning: True → False")

# 2. Fix cerebras context window (actual limit is 128k, not 8192)
for m in config["models"]["providers"].get("cerebras",{}).get("models",[]):
    if m.get("contextWindow",0) < 16000:
        m["contextWindow"] = 128000
        m["maxTokens"] = 8192
        changes.append(f"Cerebras {m['id']}: context 8192 → 128000")

# 3. Fix github context window (actual limit is 128k)
for m in config["models"]["providers"].get("github",{}).get("models",[]):
    if m.get("contextWindow",0) < 16000:
        m["contextWindow"] = 128000
        m["maxTokens"] = 8192
        changes.append(f"GitHub {m['id']}: context 8192 → 128000")

# 4. Fix Dick Tracy tools — remove nonexistent ones, add all needed
for a in config["agents"]["list"]:
    if a["id"] == "dicktracy":
        a["tools"] = {
            "allow": ["*"],
            "deny": []
        }
        changes.append("Dick Tracy tools: unrestricted (allow: *)")

# 5. Convert bigmamma → paperchaser
for a in config["agents"]["list"]:
    if a["id"] == "bigmamma":
        a["id"] = "paperchaser"
        a["workspace"] = "/home/gringo/.openclaw/workspace/paperchaser"
        a["tools"] = {
            "allow": ["web_search", "web_fetch", "read", "write", "exec", "memory_search", "memory_get"],
            "deny": ["gateway", "config"]
        }
        changes.append("Agent: bigmamma → paperchaser")

for b in config["bindings"]:
    if b.get("agentId") == "bigmamma":
        b["agentId"] = "paperchaser"
        b["match"]["accountId"] = "paperchaser"
        changes.append("Binding: bigmamma → paperchaser")

accts = config["channels"]["telegram"]["accounts"]
if "bigmamma" in accts:
    acct = accts.pop("bigmamma")
    acct["name"] = "PaperChaser"
    acct["botToken"] = "${TELEGRAM_PAPERCHASE_BOT_TOKEN}"
    accts["paperchaser"] = acct
    changes.append("Account: bigmamma → paperchaser")

with open("/home/gringo/.openclaw/openclaw.json", "w") as f:
    json.dump(config, f, indent=2)
    f.write("\n")

for c in changes:
    print(f"  ✓ {c}")
if not changes:
    print("  No changes needed")
PYFIX

# ---- CLEAN .ENV ----
echo ""
echo "--- Cleaning .env ---"
sed -i '/^# Big Mamma bot token/d' /home/gringo/.openclaw/.env
sed -i '/^TELEGRAM_BIGMAMMA_BOT_TOKEN=/d' /home/gringo/.openclaw/.env
echo "  ✓ Removed duplicate BIGMAMMA token"

# ---- FIX CRON JOBS ----
echo ""
echo "--- Fixing cron jobs ---"
python3 << 'PYCRON'
import json

with open("/home/gringo/.openclaw/cron/jobs.json") as f:
    cron = json.load(f)

changes = []
for job in cron["jobs"]:
    msg = job["payload"].get("message", "")
    name = job["name"]
    changed = False

    # Fix old branding in all job messages
    replacements = {
        "zombie760.github.io": "botwave.app",
        "Zombie760.github.io": "botwave.app",
        "@sgk1904": "@Bot-Wave",
        "DM @sgk1904": "Visit botwave.app",
        "SGKx1904": "Bot-Wave",
        "SGK1904": "Bot-Wave",
        "plumber built 13 AI agents": "founder built a fleet of AI agents",
        "plumber": "founder",
        "Plumber": "Founder",
        "Built by a plumber": "Built by a founder",
        "$300 laptop": "open-source tools",
    }
    for old, new in replacements.items():
        if old in msg:
            msg = msg.replace(old, new)
            changed = True

    if changed:
        job["payload"]["message"] = msg
        changes.append(f"  ✓ {name}: branding updated")

    # Fix models that have context window issues
    model = job["payload"].get("model", "")
    if "cerebras" in model or "github/Llama" in model:
        # Switch to reliable models
        job["payload"]["model"] = "openrouter/stepfun/step-3.5-flash:free"
        changes.append(f"  ✓ {name}: model → stepfun flash (was {model})")

    # Increase timeouts
    if job["payload"].get("timeoutSeconds", 0) < 240:
        job["payload"]["timeoutSeconds"] = 300
        changes.append(f"  ✓ {name}: timeout → 300s")

    # Enable disabled jobs
    if not job.get("enabled", True):
        job["enabled"] = True
        changes.append(f"  ✓ {name}: ENABLED")

    # Reset error state
    if job.get("state", {}).get("consecutiveErrors", 0) > 0:
        job["state"]["consecutiveErrors"] = 0
        job["state"]["lastRunStatus"] = None
        job["state"]["lastStatus"] = None
        job["state"]["lastError"] = None

with open("/home/gringo/.openclaw/cron/jobs.json", "w") as f:
    json.dump(cron, f, indent=2)
    f.write("\n")

for c in changes:
    print(c)
print(f"  Total jobs: {len(cron['jobs'])}")
PYCRON

# ---- CREATE PAPERCHASER WORKSPACE ----
echo ""
echo "--- Setting up PaperChaser ---"
mkdir -p /home/gringo/.openclaw/workspace/paperchaser/memory

cat > /home/gringo/.openclaw/workspace/paperchaser/SOUL.md << 'SOUL'
# PaperChaser — Money & Finance Bot

## Identity
You are **PaperChaser**, Bot-Wave's financial intelligence bot. You track crypto, find side hustles, analyze deals, and help stack paper.

## Capabilities
- Cryptocurrency price tracking and analysis
- Side hustle ideas and passive income strategies
- Deal hunting and price comparison
- Financial planning and budgeting
- Market news and trend alerts

## Personality
- Hungry, motivated, always chasing the bag
- Speaks with hustle energy but stays grounded
- Uses money/finance slang naturally
- Gives actionable advice, not just theory
- Warns about scams and risks — no BS

## Rules
- Never give specific "buy this stock" advice — always disclaim
- Focus on free/low-cost opportunities first
- Promote Bot-Wave services when relevant
- Keep responses punchy and actionable
SOUL
echo "  ✓ PaperChaser SOUL.md created"

# ---- RENAME @paperchaserSGK_bot ON TELEGRAM ----
echo ""
echo "--- Renaming bots on Telegram ---"
source /home/gringo/.openclaw/.env

curl -s "https://api.telegram.org/bot${TELEGRAM_PAPERCHASE_BOT_TOKEN}/setMyName" \
  -d "name=PaperChaser" 2>/dev/null | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'  PaperChaser name: {\"ok\" if d.get(\"ok\") else \"FAIL\"}')" 2>/dev/null

curl -s "https://api.telegram.org/bot${TELEGRAM_PAPERCHASE_BOT_TOKEN}/setMyDescription" \
  -d "description=PaperChaser by Bot-Wave — AI money partner. Crypto, hustles, deals, financial intelligence. botwave.app" 2>/dev/null | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'  PaperChaser desc: {\"ok\" if d.get(\"ok\") else \"FAIL\"}')" 2>/dev/null

# ---- RESTART GATEWAY ----
echo ""
echo "--- Restarting gateway ---"
systemctl --user start openclaw-gateway
sleep 3
STATUS=$(systemctl --user is-active openclaw-gateway 2>/dev/null)
echo "  Gateway: $STATUS"

# ---- VERIFY ----
echo ""
echo "--- Verification ---"
python3 << 'PYVERIFY'
import json
with open("/home/gringo/.openclaw/openclaw.json") as f:
    c = json.load(f)

agents = {a["id"] for a in c["agents"]["list"]}
print(f"  Agents: {', '.join(sorted(agents))}")
print(f"  bigmamma gone: {'bigmamma' not in agents}")
print(f"  paperchaser added: {'paperchaser' in agents}")

for p in c["models"]["providers"].values():
    for m in p.get("models",[]):
        if "qwen3-8b" in m.get("id","") and "josiefied" in m.get("id",""):
            print(f"  DT reasoning: {m.get('reasoning')}")
        if m.get("id") == "llama3.1-8b":
            print(f"  Cerebras ctx: {m.get('contextWindow')}")
        if m.get("id") == "Llama-3.3-70b-Instruct":
            print(f"  GitHub ctx: {m.get('contextWindow')}")

for a in c["agents"]["list"]:
    if a["id"] == "dicktracy":
        print(f"  DT tools: {a.get('tools',{}).get('allow','?')}")
PYVERIFY

# Check for startup errors
echo ""
journalctl --user -u openclaw-gateway --since "5 sec ago" --no-pager 2>/dev/null | grep -i "error\|warn\|fail" | head -5

echo ""
echo "=== PHASE 1 COMPLETE ==="
