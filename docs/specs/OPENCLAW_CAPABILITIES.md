# OpenClaw Capabilities for Botwave Integration

**Document:** OpenClaw Capability Matrix for Botwave Platform
**Version:** 1.0
**Date:** April 6, 2026
**Purpose:** Document how Botwave can leverage OpenClaw's AI infrastructure

---

## Executive Summary

OpenClaw is a local-first AI gateway that provides unified access to multiple LLM providers. Botwave can leverage OpenClaw to:

1. **Access free AI models** through OpenRouter and local providers
2. **Implement intelligent failover** between providers
3. **Run vision-capable models** for blueprint analysis
4. **Maintain privacy** with local Ollama models
5. **Reduce costs** using free tiers before paid fallback

---

## Provider Configuration

Based on `/home/gringo/botwave_organized/docs/source-reference/openclaw-config/openclaw-sanitized.json`:

### 1. Local Ollama (Primary - FREE)

| Model | Context | Input | Cost | Best For |
|-------|---------|-------|------|----------|
| llama3.2-vision | 128K | Text + Image | FREE | Blueprint analysis, photo takeoff |
| qwen3-4b | 16K | Text | FREE | Quick responses, chat |
| qwen3-8b | 17K | Text | FREE | Reasoning, complex queries |
| codellama | 16K | Text | FREE | Code generation |

**Botwave Integration:**
```yaml
# config/ai_providers.yaml
ollama:
  enabled: true
  host: "http://localhost:11434"
  models:
    - name: "llama3.2-vision"
      description: "Blueprint reading, photo analysis"
    - name: "qwen3-8b"
      description: "General construction queries"
```

### 2. OpenRouter (Fallback - FREE TIER)

| Model | Provider | Cost | Context | Best For |
|-------|----------|------|---------|----------|
| gemini-2.0-flash-exp:free | Google | FREE | 1M tokens | High-volume processing |
| llama-3.3-70b-instruct:free | Meta | FREE | 128K | Complex reasoning |
| gemma-3-27b-it:free | Google | FREE | 131K | Balanced performance |
| mistral-small-3.1-24b:free | Mistral | FREE | 128K | Fast responses |

**Rate Limits:**
- 20 requests/minute on free tier
- 50 requests/day on some models
- No API key required for basic access

### 3. Groq (Fast Inference - FREE TIER)

| Model | Speed | Cost | Best For |
|-------|-------|------|----------|
| llama-3.3-70b-versatile | Very Fast | FREE | Real-time chat |
| mixtral-8x7b-32768 | Fast | FREE | Large context |

**Rate Limits:**
- 20 requests/minute
- 200 requests/day

### 4. GitHub Models (Developer - FREE)

| Model | Rate Limit | Best For |
|-------|------------|----------|
| gpt-4o-mini | 50 req/day | Reliable fallback |

### 5. Anthropic Claude (Paid - Premium)

| Model | Cost | Best For |
|-------|------|----------|
| claude-3-sonnet | $3/million tokens | High-accuracy vision |
| claude-3-opus | $15/million tokens | Complex analysis |

**Usage:** Premium tier only when free options exhausted

---

## Vision Model Comparison for Blueprint Analysis

| Model | Provider | Accuracy | Speed | Cost | Recommendation |
|-------|----------|----------|-------|------|----------------|
| llama3.2-vision | Ollama | Medium | Medium | FREE | **Primary** - Local, private |
| gemini-2.0-flash | OpenRouter | High | Fast | FREE | **Secondary** - Large context |
| claude-3-sonnet | Anthropic | Very High | Medium | PAID | **Premium** - Best accuracy |

**Botwave Vision Pipeline:**
1. Try Ollama llama3.2-vision first (local, fast, free)
2. Fallback to Gemini on OpenRouter if Ollama unavailable
3. Use Claude only for critical high-value bids

---

## Integration Architecture

### Failover Chain

```
┌─────────────────┐
│  User Request   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│  Ollama Local   │────▶│ OpenRouter Free │
│  (llama3.2)     │     │ (Gemini)        │
└────────┬────────┘     └────────┬────────┘
         │                       │
    Success │                  Success
         │                       │
         ▼                       ▼
┌─────────────────┐     ┌─────────────────┐
│    Response     │     │    Response     │
└─────────────────┘     └─────────────────┘
         │                       │
         └───────────┬───────────┘
                     │
               ┌─────▼─────┐
               │  Groq     │
               │  (Free)   │
               └─────┬─────┘
                     │
               ┌─────▼─────┐
               │ GitHub    │
               │ Models    │
               └─────┬─────┘
                     │
               ┌─────▼─────┐
               │ Anthropic │
               │ (Paid)    │
               └───────────┘
```

### Configuration for Botwave

```python
# src/core/openclaw_client.py
import os
from typing import Optional, Dict, List

class OpenClawClient:
    """
    Unified AI client for Botwave with automatic failover.
    Prioritizes free tiers, falls back to paid only when necessary.
    """

    PROVIDER_CHAIN = [
        {"name": "ollama", "url": "http://localhost:11434/v1", "cost": "free"},
        {"name": "openrouter", "url": "https://openrouter.ai/api/v1", "cost": "free"},
        {"name": "groq", "url": "https://api.groq.com/openai/v1", "cost": "free_tier"},
        {"name": "github", "url": "https://models.inference.ai.azure.com", "cost": "free_tier"},
    ]

    VISION_MODELS = {
        "ollama": "llama3.2-vision",
        "openrouter": "google/gemini-2.0-flash-exp:free",
        "anthropic": "claude-3-sonnet-20240229"
    }

    CHAT_MODELS = {
        "ollama": "qwen3-8b",
        "openrouter": "meta-llama/llama-3.3-70b-instruct:free",
        "groq": "llama-3.3-70b-versatile",
        "github": "gpt-4o-mini"
    }
```

---

## Use Cases for Botwave

### 1. Blueprint Vision Analysis

```python
async def analyze_blueprint(image_data: bytes, trade_type: str) -> dict:
    """
    Analyze construction blueprint using vision models.
    Tries free providers first, falls back to paid only if needed.
    """
    client = OpenClawClient()

    # Try Ollama first (local, free, private)
    result = await client.vision_analyze(
        image=image_data,
        model="llama3.2-vision",
        prompt=get_trade_prompt(trade_type)
    )

    if result.confidence > 0.7:
        return result

    # Fallback to Gemini for better accuracy
    return await client.vision_analyze(
        image=image_data,
        model="gemini-2.0-flash",
        prompt=get_trade_prompt(trade_type)
    )
```

### 2. Construction Chat Support

```python
async def chat_with_contractor(message: str, history: list) -> str:
    """
    Handle contractor queries with trade-specific context.
    Uses fastest available free model.
    """
    client = OpenClawClient()

    # Groq is fastest for chat
    return await client.chat(
        messages=history + [{"role": "user", "content": message}],
        model="llama-3.3-70b-versatile",
        provider="groq"
    )
```

### 3. Material Takeoff Generation

```python
async def generate_takeoff(rooms: list, trade_type: str) -> dict:
    """
    Generate material lists from room data.
    Uses local Ollama for cost savings on bulk operations.
    """
    client = OpenClawClient()

    return await client.complete(
        prompt=format_takeoff_prompt(rooms, trade_type),
        model="qwen3-8b",
        provider="ollama",
        temperature=0.2  # Lower for consistent output
    )
```

---

## Cost Analysis

### Monthly Usage Estimates

| Feature | Requests/Month | Provider | Cost |
|---------|---------------|----------|------|
| Blueprint Analysis | 100 | Ollama (local) | $0 |
| Chat Support | 1,000 | Groq Free | $0 |
| Quote Generation | 500 | Ollama | $0 |
| Fallback Claude | 50 | Anthropic | ~$7.50 |
| **Total** | | | **$7.50/month** |

**vs. Pure OpenAI GPT-4:** ~$500+/month

---

## Security Considerations

### Data Privacy by Provider

| Provider | Data Privacy | Recommendation |
|----------|--------------|----------------|
| Ollama (Local) | Complete privacy | **Use for sensitive blueprints** |
| OpenRouter | Aggregated logs | Use for general queries |
| Groq | Server logs | Use for non-sensitive chat |
| Anthropic | Retained for training | **Avoid for proprietary blueprints** |

### Best Practices

1. **Run Ollama locally** for all blueprint analysis
2. **Cache responses** to reduce API calls
3. **Use free tiers** for 95% of operations
4. **Reserve Claude** for edge cases only
5. **Never send** proprietary blueprints to cloud providers

---

## Implementation Checklist

- [ ] Install Ollama with llama3.2-vision model
- [ ] Configure OpenRouter free tier (no API key needed)
- [ ] Set up Groq account for fast chat responses
- [ ] Implement failover chain in OpenClawClient
- [ ] Add caching layer for repeated queries
- [ ] Configure cost monitoring and alerts
- [ ] Document provider limits and fallbacks

---

## Appendix: Model Reference

### Vision-Capable Models (for Blueprints)

| Model | Provider | Context | Strengths |
|-------|----------|---------|-----------|
| llama3.2-vision | Ollama | 128K | Local, fast, privacy |
| gemini-2.0-flash | OpenRouter | 1M | Huge context, fast |
| claude-3-sonnet | Anthropic | 200K | Best accuracy |
| gpt-4o | OpenAI | 128K | Good balance |

### Text-Only Models (for Chat/Queries)

| Model | Provider | Context | Best For |
|-------|----------|---------|----------|
| qwen3-8b | Ollama | 17K | Local chat |
| llama-3.3-70b | Groq | 128K | Fast responses |
| mixtral-8x7b | Groq | 32K | Reasoning |
| gpt-4o-mini | GitHub | 128K | Reliable fallback |

---

**Document Status:** Complete
**Next Step:** Implement OpenClawClient class with failover logic
