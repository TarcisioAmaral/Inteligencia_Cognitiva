"""
Rate Limiter por Domínio — DeepSearch V2
Token bucket assíncrono com configuração via .env
"""

import asyncio
import time
import os
from typing import Dict, Optional


class DomainRateLimiter:
    """
    Token bucket rate limiter por domínio.
    Cada domínio tem seu próprio bucket independente.
    """

    # Limites padrão (requests por minuto) por domínio
    DEFAULT_LIMITS = {
        "instagram.com": int(os.getenv("INSTAGRAM_REQUESTS_PER_MIN", "8")),
        "twitter.com":   int(os.getenv("TWITTER_REQUESTS_PER_MIN", "10")),
        "x.com":         int(os.getenv("TWITTER_REQUESTS_PER_MIN", "10")),
        "linkedin.com":  int(os.getenv("LINKEDIN_REQUESTS_PER_MIN", "5")),
        "youtube.com":   int(os.getenv("YOUTUBE_REQUESTS_PER_MIN", "20")),
        "youtu.be":      int(os.getenv("YOUTUBE_REQUESTS_PER_MIN", "20")),
        "reddit.com":    int(os.getenv("REDDIT_REQUESTS_PER_MIN", "60")),
        "google.com":    5,
        "bing.com":      10,
        "duckduckgo.com": 15,
        "DEFAULT":       int(os.getenv("DEFAULT_REQUESTS_PER_MIN", "30")),
    }

    # Delays mínimos entre requests (segundos)
    DELAYS = {
        "instagram.com": (
            float(os.getenv("INSTAGRAM_DELAY_MIN", "3")),
            float(os.getenv("INSTAGRAM_DELAY_MAX", "7")),
        ),
        "twitter.com":   (float(os.getenv("DELAY_MIN", "2")), float(os.getenv("DELAY_MAX", "5"))),
        "linkedin.com":  (
            float(os.getenv("LINKEDIN_DELAY_MIN", "5")),
            float(os.getenv("LINKEDIN_DELAY_MAX", "10")),
        ),
        "youtube.com":   (1.0, 3.0),
        "reddit.com":    (0.5, 1.0),
        "DEFAULT":       (float(os.getenv("DELAY_MIN", "2")), float(os.getenv("DELAY_MAX", "4"))),
    }

    def __init__(self):
        self._buckets: Dict[str, _TokenBucket] = {}
        self._last_request: Dict[str, float] = {}
        self._lock = asyncio.Lock()

    def _normalize_domain(self, domain: str) -> str:
        """Normalize domain (strip www., subdomains)."""
        domain = domain.lower().replace("www.", "")
        # Match on known domains
        for known in self.DEFAULT_LIMITS:
            if known != "DEFAULT" and domain.endswith(known):
                return known
        return domain

    def _get_bucket(self, domain: str) -> "_TokenBucket":
        """Get or create token bucket for domain."""
        if domain not in self._buckets:
            rpm = self.DEFAULT_LIMITS.get(domain, self.DEFAULT_LIMITS["DEFAULT"])
            self._buckets[domain] = _TokenBucket(rate=rpm / 60.0, capacity=max(rpm // 10, 1))
        return self._buckets[domain]

    def _get_delay(self, domain: str) -> float:
        """Get random delay for domain."""
        import random
        delay_range = self.DELAYS.get(domain, self.DELAYS["DEFAULT"])
        return random.uniform(*delay_range)

    async def acquire(self, domain: str):
        """
        Acquire rate limit token for domain.
        Will sleep if needed to respect limits.
        """
        async with self._lock:
            domain = self._normalize_domain(domain)
            bucket = self._get_bucket(domain)

            # Wait for token
            while not bucket.consume():
                await asyncio.sleep(0.1)

            # Enforce minimum delay
            now = time.monotonic()
            last = self._last_request.get(domain, 0)
            min_delay = self._get_delay(domain)
            elapsed = now - last

            if elapsed < min_delay:
                await asyncio.sleep(min_delay - elapsed)

            self._last_request[domain] = time.monotonic()

    def acquire_sync(self, domain: str):
        """Synchronous version of acquire."""
        import random
        domain = self._normalize_domain(domain)
        bucket = self._get_bucket(domain)

        while not bucket.consume():
            time.sleep(0.1)

        now = time.monotonic()
        last = self._last_request.get(domain, 0)
        delay_range = self.DELAYS.get(domain, self.DELAYS["DEFAULT"])
        min_delay = random.uniform(*delay_range)
        elapsed = now - last

        if elapsed < min_delay:
            time.sleep(min_delay - elapsed)

        self._last_request[domain] = time.monotonic()

    @classmethod
    def from_url(cls, url: str) -> str:
        """Extract domain from URL."""
        from urllib.parse import urlparse
        try:
            return urlparse(url).netloc.replace("www.", "")
        except Exception:
            return "unknown"


class _TokenBucket:
    """Simple token bucket implementation."""

    def __init__(self, rate: float, capacity: float):
        self.rate = rate          # tokens per second
        self.capacity = capacity  # max tokens
        self.tokens = capacity
        self._last_refill = time.monotonic()

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self._last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        self._last_refill = now

    def consume(self, tokens: float = 1.0) -> bool:
        self._refill()
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False


# Singleton global
_rate_limiter: Optional[DomainRateLimiter] = None


def get_rate_limiter() -> DomainRateLimiter:
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = DomainRateLimiter()
    return _rate_limiter
