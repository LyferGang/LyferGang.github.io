#!/usr/bin/env python3
"""
Model Router - Multi-provider AI with intelligent failover

Enterprise-grade circuit breaker pattern for AI providers.
Prioritizes free tiers, falls back to paid only when necessary.
"""

import asyncio
import base64
import json
import logging
import os
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Callable
from functools import wraps
import aiohttp

logger = logging.getLogger("botwave.model_router")


class ProviderStatus(Enum):
    """Circuit breaker states for providers."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class VisionProvider(Enum):
    """Supported vision-capable providers."""
    OLLAMA = "ollama"
    OPENROUTER = "openrouter"
    ANTHROPIC = "anthropic"
    GROQ = "groq"
    GITHUB = "github"


@dataclass
class ProviderConfig:
    """Configuration for an AI provider."""
    name: VisionProvider
    base_url: str
    api_key: Optional[str] = None
    api_key_env: Optional[str] = None
    model: str = ""
    max_retries: int = 3
    timeout: int = 60
    cost_tier: str = "free"  # free, free_tier, paid
    priority: int = 1

    def get_api_key(self) -> Optional[str]:
        """Get API key from environment or direct config."""
        if self.api_key:
            return self.api_key
        if self.api_key_env:
            return os.getenv(self.api_key_env)
        return None


@dataclass
class ProviderHealth:
    """Health metrics for a provider."""
    status: ProviderStatus = ProviderStatus.HEALTHY
    last_success: float = field(default_factory=time.time)
    last_failure: Optional[float] = None
    consecutive_failures: int = 0
    total_requests: int = 0
    successful_requests: int = 0
    average_latency: float = 0.0

    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 1.0
        return self.successful_requests / self.total_requests

    def record_success(self, latency: float):
        self.last_success = time.time()
        self.consecutive_failures = 0
        self.total_requests += 1
        self.successful_requests += 1
        # Exponential moving average for latency
        self.average_latency = 0.9 * self.average_latency + 0.1 * latency

        # Recover from degraded state
        if self.status == ProviderStatus.DEGRADED and self.success_rate > 0.8:
            self.status = ProviderStatus.HEALTHY

    def record_failure(self):
        self.last_failure = time.time()
        self.consecutive_failures += 1
        self.total_requests += 1

        # Circuit breaker logic
        if self.consecutive_failures >= 5:
            self.status = ProviderStatus.UNHEALTHY
        elif self.consecutive_failures >= 3:
            self.status = ProviderStatus.DEGRADED


class CircuitBreaker:
    """Circuit breaker decorator for provider calls."""

    def __init__(self, provider_health: ProviderHealth, failure_threshold: int = 3):
        self.health = provider_health
        self.failure_threshold = failure_threshold

    def __call__(self, func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if self.health.status == ProviderStatus.UNHEALTHY:
                raise ProviderUnavailableError(
                    f"Provider circuit breaker open: {self.health.status.value}"
                )

            try:
                start = time.time()
                result = await func(*args, **kwargs)
                latency = time.time() - start
                self.health.record_success(latency)
                return result
            except Exception as e:
                self.health.record_failure()
                raise

        return wrapper


class ProviderUnavailableError(Exception):
    """Raised when a provider is unavailable."""
    pass


class ModelRouter:
    """
    Enterprise-grade model router with intelligent failover.

    Features:
    - Circuit breaker pattern for reliability
    - Priority-based provider selection
    - Health monitoring and metrics
    - Automatic failover chain
    - Cost optimization (free tiers first)

    Usage:
        router = ModelRouter()

        # Vision analysis with automatic failover
        result = await router.vision_analyze(
            image_b64=base64_image,
            prompt="Analyze this blueprint..."
        )
    """

    DEFAULT_PROVIDERS = [
        ProviderConfig(
            name=VisionProvider.OLLAMA,
            base_url=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            model="llama3.2-vision",
            cost_tier="free",
            priority=1,
            timeout=120,  # Local can be slower
        ),
        ProviderConfig(
            name=VisionProvider.OPENROUTER,
            base_url="https://openrouter.ai/api/v1",
            api_key_env="OPENROUTER_API_KEY",
            model="google/gemini-2.0-flash-exp:free",
            cost_tier="free",
            priority=2,
            timeout=60,
        ),
        ProviderConfig(
            name=VisionProvider.GROQ,
            base_url="https://api.groq.com/openai/v1",
            api_key_env="GROQ_API_KEY",
            model="llama-3.2-11b-vision-preview",
            cost_tier="free_tier",
            priority=3,
            timeout=30,
        ),
        ProviderConfig(
            name=VisionProvider.GITHUB,
            base_url="https://models.inference.ai.azure.com",
            api_key_env="GITHUB_TOKEN",
            model="gpt-4o-mini",
            cost_tier="free_tier",
            priority=4,
            timeout=30,
        ),
        ProviderConfig(
            name=VisionProvider.ANTHROPIC,
            base_url="https://api.anthropic.com/v1",
            api_key_env="ANTHROPIC_API_KEY",
            model="claude-3-sonnet-20240229",
            cost_tier="paid",
            priority=5,
            timeout=60,
        ),
    ]

    def __init__(self, providers: Optional[List[ProviderConfig]] = None):
        """
        Initialize model router.

        Args:
            providers: Custom provider list, or None for defaults
        """
        self.providers = providers or self.DEFAULT_PROVIDERS
        self.health: Dict[VisionProvider, ProviderHealth] = {
            p.name: ProviderHealth() for p in self.providers
        }

        # Sort by priority
        self.providers.sort(key=lambda p: p.priority)

        logger.info(f"ModelRouter initialized with {len(self.providers)} providers")

    async def vision_analyze(
        self,
        image_b64: str,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 1500,
        temperature: float = 0.4,
        preferred_provider: Optional[VisionProvider] = None,
    ) -> Dict[str, Any]:
        """
        Analyze an image using vision-capable models.

        Args:
            image_b64: Base64-encoded image
            prompt: Analysis prompt
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            preferred_provider: Try this provider first

        Returns:
            Dict with 'content', 'model', 'provider', 'tokens', 'latency'

        Raises:
            ProviderUnavailableError: If all providers fail
        """
        errors = []

        # Determine provider order
        providers = self.providers.copy()
        if preferred_provider:
            # Move preferred provider to front
            providers.sort(key=lambda p: 0 if p.name == preferred_provider else p.priority)

        # Filter out unhealthy providers unless all are unhealthy
        healthy_providers = [p for p in providers if self.health[p.name].status != ProviderStatus.UNHEALTHY]
        if healthy_providers:
            providers = healthy_providers

        for provider in providers:
            try:
                result = await self._call_provider(
                    provider=provider,
                    image_b64=image_b64,
                    prompt=prompt,
                    system_prompt=system_prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )

                logger.info(f"Vision analysis succeeded with {provider.name.value}")
                return result

            except Exception as e:
                logger.warning(f"Provider {provider.name.value} failed: {e}")
                errors.append((provider.name.value, str(e)))
                continue

        # All providers failed
        raise ProviderUnavailableError(
            f"All providers failed. Errors: {errors}"
        )

    async def _call_provider(
        self,
        provider: ProviderConfig,
        image_b64: str,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> Dict[str, Any]:
        """Call specific provider API."""

        health = self.health[provider.name]

        # Circuit breaker check
        if health.status == ProviderStatus.UNHEALTHY:
            raise ProviderUnavailableError(f"Provider {provider.name.value} circuit open")

        start_time = time.time()

        try:
            if provider.name == VisionProvider.OLLAMA:
                return await self._call_ollama(
                    provider, image_b64, prompt, system_prompt, max_tokens, temperature
                )
            elif provider.name == VisionProvider.OPENROUTER:
                return await self._call_openrouter(
                    provider, image_b64, prompt, system_prompt, max_tokens, temperature
                )
            elif provider.name == VisionProvider.GROQ:
                return await self._call_groq(
                    provider, image_b64, prompt, system_prompt, max_tokens, temperature
                )
            elif provider.name == VisionProvider.GITHUB:
                return await self._call_github(
                    provider, image_b64, prompt, system_prompt, max_tokens, temperature
                )
            elif provider.name == VisionProvider.ANTHROPIC:
                return await self._call_anthropic(
                    provider, image_b64, prompt, system_prompt, max_tokens, temperature
                )
            else:
                raise ValueError(f"Unknown provider: {provider.name}")

        except Exception as e:
            health.record_failure()
            raise

    async def _call_ollama(
        self,
        provider: ProviderConfig,
        image_b64: str,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> Dict[str, Any]:
        """Call Ollama API."""
        url = f"{provider.base_url}/api/chat"

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({
            "role": "user",
            "content": prompt,
            "images": [image_b64]
        })

        payload = {
            "model": provider.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            }
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=provider.timeout)
            ) as response:
                if response.status != 200:
                    raise ProviderUnavailableError(f"Ollama error: {response.status}")

                data = await response.json()

                return {
                    "content": data.get("message", {}).get("content", ""),
                    "model": provider.model,
                    "provider": provider.name.value,
                    "tokens": data.get("eval_count", 0),
                    "latency": time.time() - start_time,
                }

    async def _call_openrouter(
        self,
        provider: ProviderConfig,
        image_b64: str,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> Dict[str, Any]:
        """Call OpenRouter API."""
        url = f"{provider.base_url}/chat/completions"

        api_key = provider.get_api_key()
        if not api_key:
            raise ProviderUnavailableError("OpenRouter API key not configured")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://botwave.app",
            "X-Title": "Botwave Construction AI",
        }

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                {"type": "text", "text": prompt}
            ]
        })

        payload = {
            "model": provider.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=provider.timeout)
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise ProviderUnavailableError(f"OpenRouter error: {response.status} - {text}")

                data = await response.json()

                return {
                    "content": data["choices"][0]["message"]["content"],
                    "model": data.get("model", provider.model),
                    "provider": provider.name.value,
                    "tokens": data.get("usage", {}).get("total_tokens", 0),
                    "latency": time.time() - start_time,
                }

    async def _call_groq(
        self,
        provider: ProviderConfig,
        image_b64: str,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> Dict[str, Any]:
        """Call Groq API."""
        url = f"{provider.base_url}/chat/completions"

        api_key = provider.get_api_key()
        if not api_key:
            raise ProviderUnavailableError("Groq API key not configured")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                {"type": "text", "text": prompt}
            ]
        })

        payload = {
            "model": provider.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=provider.timeout)
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise ProviderUnavailableError(f"Groq error: {response.status} - {text}")

                data = await response.json()

                return {
                    "content": data["choices"][0]["message"]["content"],
                    "model": data.get("model", provider.model),
                    "provider": provider.name.value,
                    "tokens": data.get("usage", {}).get("total_tokens", 0),
                    "latency": time.time() - start_time,
                }

    async def _call_github(
        self,
        provider: ProviderConfig,
        image_b64: str,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> Dict[str, Any]:
        """Call GitHub Models API."""
        url = provider.base_url

        api_key = provider.get_api_key()
        if not api_key:
            raise ProviderUnavailableError("GitHub token not configured")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                {"type": "text", "text": prompt}
            ]
        })

        payload = {
            "model": provider.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=provider.timeout)
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise ProviderUnavailableError(f"GitHub Models error: {response.status} - {text}")

                data = await response.json()

                return {
                    "content": data["choices"][0]["message"]["content"],
                    "model": data.get("model", provider.model),
                    "provider": provider.name.value,
                    "tokens": data.get("usage", {}).get("total_tokens", 0),
                    "latency": time.time() - start_time,
                }

    async def _call_anthropic(
        self,
        provider: ProviderConfig,
        image_b64: str,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> Dict[str, Any]:
        """Call Anthropic Claude API."""
        url = f"{provider.base_url}/messages"

        api_key = provider.get_api_key()
        if not api_key:
            raise ProviderUnavailableError("Anthropic API key not configured")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Anthropic-Version": "2023-06-01",
        }

        content = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": image_b64,
                }
            },
            {
                "type": "text",
                "text": prompt
            }
        ]

        payload = {
            "model": provider.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": content}],
        }

        if system_prompt:
            payload["system"] = system_prompt

        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=provider.timeout)
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise ProviderUnavailableError(f"Anthropic error: {response.status} - {text}")

                data = await response.json()

                return {
                    "content": data["content"][0]["text"],
                    "model": provider.model,
                    "provider": provider.name.value,
                    "tokens": data.get("usage", {}).get("input_tokens", 0) + data.get("usage", {}).get("output_tokens", 0),
                    "latency": time.time() - start_time,
                }

    def get_health_status(self) -> Dict[str, Dict]:
        """Get health status of all providers."""
        return {
            provider.value: {
                "status": self.health[provider].status.value,
                "success_rate": self.health[provider].success_rate,
                "avg_latency": self.health[provider].average_latency,
                "total_requests": self.health[provider].total_requests,
            }
            for provider in VisionProvider
        }
