"""
Circuit Breaker por Plataforma — DeepSearch V2
Estados: CLOSED (normal) → OPEN (falhou) → HALF_OPEN (testando)
"""

import time
import os
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, Optional, Callable, Any


class CircuitState(Enum):
    CLOSED = "closed"       # Normal — requests passam
    OPEN = "open"           # Falhou — requests bloqueados
    HALF_OPEN = "half_open" # Testando — 1 request de teste


@dataclass
class CircuitStats:
    failures: int = 0
    successes: int = 0
    last_failure_at: Optional[float] = None
    last_success_at: Optional[float] = None
    state: CircuitState = CircuitState.CLOSED
    opened_at: Optional[float] = None


class CircuitBreaker:
    """
    Circuit breaker por plataforma.
    - 3 falhas consecutivas → OPEN por 1h
    - Após timeout → HALF_OPEN
    - Sucesso em HALF_OPEN → CLOSED
    - Falha em HALF_OPEN → OPEN (mais 1h)
    """

    def __init__(
        self,
        platform: str,
        failure_threshold: int = None,
        timeout_seconds: float = None,
    ):
        self.platform = platform
        self.failure_threshold = failure_threshold or int(
            os.getenv("CIRCUIT_BREAKER_THRESHOLD", "3")
        )
        self.timeout_seconds = timeout_seconds or float(
            os.getenv("CIRCUIT_BREAKER_TIMEOUT", "3600")
        )
        self.stats = CircuitStats()

    # ─── State machine ────────────────────────────────────────────────────────

    @property
    def state(self) -> CircuitState:
        if self.stats.state == CircuitState.OPEN:
            # Check if timeout has passed → HALF_OPEN
            if (
                self.stats.opened_at
                and time.monotonic() - self.stats.opened_at > self.timeout_seconds
            ):
                self.stats.state = CircuitState.HALF_OPEN
        return self.stats.state

    def is_open(self) -> bool:
        return self.state == CircuitState.OPEN

    def is_closed(self) -> bool:
        return self.state == CircuitState.CLOSED

    def can_attempt(self) -> bool:
        """Returns True if a request can proceed."""
        s = self.state
        return s in (CircuitState.CLOSED, CircuitState.HALF_OPEN)

    # ─── Recording ────────────────────────────────────────────────────────────

    def record_success(self):
        """Record a successful request."""
        self.stats.successes += 1
        self.stats.last_success_at = time.monotonic()
        self.stats.failures = 0  # reset consecutive failures

        if self.stats.state in (CircuitState.OPEN, CircuitState.HALF_OPEN):
            self.stats.state = CircuitState.CLOSED
            self.stats.opened_at = None

    def record_failure(self):
        """Record a failed request."""
        self.stats.failures += 1
        self.stats.last_failure_at = time.monotonic()

        if self.stats.failures >= self.failure_threshold:
            if self.stats.state != CircuitState.OPEN:
                self.stats.state = CircuitState.OPEN
                self.stats.opened_at = time.monotonic()

    # ─── Decorator / context ─────────────────────────────────────────────────

    def call(self, func: Callable, *args, fallback=None, **kwargs) -> Any:
        """
        Execute func with circuit breaker protection.
        If circuit is open, returns fallback immediately.
        """
        if not self.can_attempt():
            if callable(fallback):
                return fallback()
            return fallback

        try:
            result = func(*args, **kwargs)
            self.record_success()
            return result
        except Exception as e:
            self.record_failure()
            raise

    async def call_async(self, coro, fallback=None):
        """Async version of call()."""
        if not self.can_attempt():
            if callable(fallback):
                return await fallback() if asyncio.iscoroutinefunction(fallback) else fallback()
            return fallback

        try:
            import asyncio
            result = await coro
            self.record_success()
            return result
        except Exception:
            self.record_failure()
            raise

    # ─── Status ───────────────────────────────────────────────────────────────

    def status(self) -> dict:
        """Returns current circuit breaker status."""
        s = self.state
        result = {
            "platform": self.platform,
            "state": s.value,
            "failures": self.stats.failures,
            "successes": self.stats.successes,
        }
        if s == CircuitState.OPEN and self.stats.opened_at:
            remaining = self.timeout_seconds - (time.monotonic() - self.stats.opened_at)
            result["retry_in_seconds"] = max(0, round(remaining))
        return result

    def reset(self):
        """Manually reset circuit breaker to CLOSED."""
        self.stats = CircuitStats()


class CircuitBreakerRegistry:
    """Registry of circuit breakers per platform."""

    PLATFORMS = [
        "youtube", "twitter", "instagram",
        "linkedin", "reddit", "podcast", "web",
    ]

    def __init__(self):
        self._breakers: Dict[str, CircuitBreaker] = {}

    def get(self, platform: str) -> CircuitBreaker:
        """Get or create circuit breaker for platform."""
        if platform not in self._breakers:
            self._breakers[platform] = CircuitBreaker(platform)
        return self._breakers[platform]

    def status_all(self) -> dict:
        """Returns status of all circuit breakers."""
        return {p: self.get(p).status() for p in self.PLATFORMS}

    def reset_all(self):
        """Reset all circuit breakers."""
        for cb in self._breakers.values():
            cb.reset()


# Singleton global
_registry: Optional[CircuitBreakerRegistry] = None


def get_circuit_registry() -> CircuitBreakerRegistry:
    global _registry
    if _registry is None:
        _registry = CircuitBreakerRegistry()
    return _registry


def get_circuit_breaker(platform: str) -> CircuitBreaker:
    """Shortcut to get circuit breaker for a platform."""
    return get_circuit_registry().get(platform)
