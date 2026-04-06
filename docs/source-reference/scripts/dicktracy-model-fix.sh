#!/bin/bash
echo "=== DICK TRACY — SWITCHING TO UNCENSORED MODEL ==="

# Stop gateway
echo "--- Stopping gateway ---"
systemctl --user stop openclaw-gateway 2>/dev/null && echo "  Stopped" || echo "  Already stopped"
sleep 1

# Update openclaw.json — change Dick Tracy's model to uncensored OpenRouter model
python3 << 'PYFIX'
import json

with open("/home/gringo/.openclaw/openclaw.json") as f:
    cfg = json.load(f)

# Find Dick Tracy agent and update model
for agent in cfg.get("agents", []):
    if agent.get("id") == "dicktracy":
        # Switch from vllm (local) to openrouter uncensored model
        agent["model"] = "openrouter/cognitivecomputations/dolphin3.0-r1-mistral-24b:free"
        print(f"  ✓ Dick Tracy model → openrouter/cognitivecomputations/dolphin3.0-r1-mistral-24b:free")
        print(f"    (Dolphin 3.0 — uncensored, no refusals, free tier)")
        break

# Also add dolphin to the openrouter models list if not there
models = cfg["models"]["providers"]["openrouter"]["models"]
dolphin_exists = any("dolphin" in m["id"] for m in models)
if not dolphin_exists:
    models.append({
        "id": "cognitivecomputations/dolphin3.0-r1-mistral-24b:free",
        "name": "Dolphin 3.0 Uncensored (OpenRouter Free)",
        "reasoning": False,
        "input": ["text"],
        "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
        "contextWindow": 32768,
        "maxTokens": 8192
    })
    print("  ✓ Dolphin 3.0 added to OpenRouter models list")

with open("/home/gringo/.openclaw/openclaw.json", "w") as f:
    json.dump(cfg, f, indent=2)
    f.write("\n")

PYFIX

# Restart gateway
echo ""
echo "--- Restarting gateway ---"
systemctl --user start openclaw-gateway
sleep 2
echo "  Gateway: $(systemctl --user is-active openclaw-gateway 2>/dev/null)"

echo ""
echo "=== DONE ==="
echo "  Dick Tracy now runs on Dolphin 3.0 (uncensored, no refusals)"
echo "  Free tier via OpenRouter — no API cost"
echo "  Supports: pentesting, red team, Kali tools, OPSEC, payloads"
