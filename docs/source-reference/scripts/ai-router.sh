#!/bin/bash
# ============================================================
# AI ROUTER — The $0 Intelligence Layer
# Routes requests to the cheapest model that can handle it
#
# TIER 1: Local Dolphin (FREE, unlimited, uncensored)
# TIER 2: Cerebras (FREE, fast, 8B)
# TIER 3: Groq (FREE, powerful, 70B)
# TIER 4: GitHub Models (FREE, 50/day, 70B)
# TIER 5: OpenRouter (FREE, 29 models)
#
# Usage:
#   ai "what is DNS"                    — Auto-routes to cheapest tier
#   ai --local "explain buffer overflow" — Force local Dolphin
#   ai --smart "write a sales email"    — Force Groq 70B
#   ai --system "You are a pirate" "tell me about treasure" — Custom system prompt
#   echo "data" | ai "summarize this"   — Pipe data in
#
# Bot-Wave Pipeline Method — AI For The Rest of Us
# ============================================================

set -euo pipefail

# --- CONFIG ---
DOLPHIN_URL="http://localhost:1234/v1/chat/completions"
DOLPHIN_MODEL="qwen3-8b-192k-context-6x-josiefied-uncensored"

CEREBRAS_URL="https://api.cerebras.ai/v1/chat/completions"
CEREBRAS_MODEL="llama3.1-8b"

GROQ_URL="https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL="llama-3.3-70b-versatile"

GITHUB_URL="https://models.inference.ai.azure.com/chat/completions"
GITHUB_MODEL="Llama-3.3-70b-Instruct"

OPENROUTER_URL="https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL="meta-llama/llama-3.3-70b-instruct:free"

# Load keys from env
[ -f "$HOME/.openclaw/.env" ] && source "$HOME/.openclaw/.env"

# --- FUNCTIONS ---

call_llm() {
    local url="$1" model="$2" key="$3" system="$4" prompt="$5"
    local auth_header=""
    [ -n "$key" ] && auth_header="Authorization: Bearer $key"

    local payload
    payload=$(jq -n \
        --arg model "$model" \
        --arg system "$system" \
        --arg prompt "$prompt" \
        '{
            model: $model,
            messages: [
                {role: "system", content: $system},
                {role: "user", content: $prompt}
            ],
            temperature: 0.7,
            max_tokens: 2048
        }')

    local response
    if [ -n "$auth_header" ]; then
        response=$(curl -s --max-time 30 -X POST "$url" \
            -H "Content-Type: application/json" \
            -H "$auth_header" \
            -d "$payload" 2>/dev/null)
    else
        response=$(curl -s --max-time 30 -X POST "$url" \
            -H "Content-Type: application/json" \
            -d "$payload" 2>/dev/null)
    fi

    # Extract response text
    local text
    text=$(echo "$response" | jq -r '.choices[0].message.content // empty' 2>/dev/null)

    if [ -n "$text" ] && [ "$text" != "null" ]; then
        echo "$text"
        return 0
    else
        return 1
    fi
}

check_local() {
    curl -s --max-time 2 "http://localhost:1234/v1/models" >/dev/null 2>&1
}

# --- ROUTING LOGIC ---

# Classify task complexity (simple heuristic — no API needed)
classify_task() {
    local prompt="$1"
    local len=${#prompt}

    # Short simple questions → local
    if [ "$len" -lt 100 ]; then
        echo "local"
        return
    fi

    # Code/technical keywords → medium (Groq 70B better)
    if echo "$prompt" | grep -qiE "write.*code|debug|refactor|architect|complex|analyze|compare|strategy|business|marketing|sales"; then
        echo "smart"
        return
    fi

    # Creative/long content → medium
    if echo "$prompt" | grep -qiE "blog|article|email|letter|essay|story|course|module|lesson"; then
        echo "smart"
        return
    fi

    # Default → local first
    echo "local"
}

route_request() {
    local system="$1" prompt="$2" force_tier="$3"
    local tier

    if [ -n "$force_tier" ]; then
        tier="$force_tier"
    else
        tier=$(classify_task "$prompt")
    fi

    case "$tier" in
        local)
            # Try local Dolphin first
            if check_local; then
                >&2 echo "[router] → Local Dolphin (FREE)"
                if call_llm "$DOLPHIN_URL" "$DOLPHIN_MODEL" "" "$system" "$prompt"; then
                    return 0
                fi
            fi
            # Fallthrough to Cerebras
            ;&
        fast)
            >&2 echo "[router] → Cerebras (FREE)"
            if call_llm "$CEREBRAS_URL" "$CEREBRAS_MODEL" "${CEREBRAS_API_KEY:-}" "$system" "$prompt"; then
                return 0
            fi
            ;&
        smart)
            >&2 echo "[router] → Groq 70B (FREE)"
            if call_llm "$GROQ_URL" "$GROQ_MODEL" "${GROQ_API_KEY:-}" "$system" "$prompt"; then
                return 0
            fi
            # Fallthrough
            >&2 echo "[router] → GitHub Models (FREE)"
            if call_llm "$GITHUB_URL" "$GITHUB_MODEL" "${GITHUB_TOKEN:-}" "$system" "$prompt"; then
                return 0
            fi
            >&2 echo "[router] → OpenRouter (FREE)"
            if call_llm "$OPENROUTER_URL" "$OPENROUTER_MODEL" "${OPENROUTER_API_KEY:-}" "$system" "$prompt"; then
                return 0
            fi
            ;;
    esac

    >&2 echo "[router] ALL PROVIDERS FAILED"
    return 1
}

# --- MAIN ---

SYSTEM_PROMPT="You are a helpful AI assistant. Be concise and direct."
FORCE_TIER=""
PROMPT=""

# Parse args
while [ $# -gt 0 ]; do
    case "$1" in
        --local)  FORCE_TIER="local"; shift ;;
        --fast)   FORCE_TIER="fast"; shift ;;
        --smart)  FORCE_TIER="smart"; shift ;;
        --system) SYSTEM_PROMPT="$2"; shift 2 ;;
        *)        PROMPT="$1"; shift ;;
    esac
done

# Read from pipe if no prompt given
if [ -z "$PROMPT" ]; then
    if [ ! -t 0 ]; then
        PIPED=$(cat)
        PROMPT="$PIPED"
    else
        echo "Usage: ai [--local|--fast|--smart] [--system 'prompt'] 'your question'"
        exit 1
    fi
fi

route_request "$SYSTEM_PROMPT" "$PROMPT" "$FORCE_TIER"
