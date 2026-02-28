"""
Cookie Session Manager — DeepSearch V2
Gerencia cookies fornecidos pelo usuário em tempo de execução.
Suporta: Instagram (sessionid), Twitter (auth_token + ct0), LinkedIn (li_at)
"""

import json
from typing import Optional


class CookieSessionManager:
    """
    Gerencia cookies fornecidos pelo usuário em runtime.
    Os cookies não são persistidos — usados apenas durante a requisição.
    """

    PLATFORMS = {
        "instagram": {
            "required_cookies": ["sessionid"],
            "optional_cookies": ["csrftoken", "ds_user_id"],
            "domain": ".instagram.com",
        },
        "twitter": {
            "required_cookies": ["auth_token"],
            "optional_cookies": ["ct0"],
            "domain": ".twitter.com",
        },
        "linkedin": {
            "required_cookies": ["li_at"],
            "optional_cookies": ["JSESSIONID"],
            "domain": ".linkedin.com",
        },
    }

    def __init__(self, user_cookies: Optional[dict] = None):
        """
        Args:
            user_cookies: dict with platform → cookie string
                          e.g. {"instagram": "sessionid=XXX; csrftoken=YYY"}
        """
        self.user_cookies = user_cookies or {}
        self._parsed: dict = {}
        self._parse_all()

    # ─── Parsing ──────────────────────────────────────────────────────────────

    def _parse_cookie_string(self, cookie_str: str) -> dict:
        """Parse 'key=val; key2=val2' into dict."""
        cookies = {}
        for part in cookie_str.split(";"):
            part = part.strip()
            if "=" in part:
                key, _, value = part.partition("=")
                cookies[key.strip()] = value.strip()
        return cookies

    def _parse_all(self):
        """Pre-parse all provided cookie strings."""
        for platform, cookie_str in self.user_cookies.items():
            if isinstance(cookie_str, str):
                self._parsed[platform] = self._parse_cookie_string(cookie_str)
            elif isinstance(cookie_str, dict):
                self._parsed[platform] = cookie_str

    # ─── Validation ───────────────────────────────────────────────────────────

    def validate(self, platform: str) -> tuple[bool, str]:
        """
        Validate that required cookies are present for a platform.
        Returns: (is_valid, error_message)
        """
        config = self.PLATFORMS.get(platform)
        if not config:
            return False, f"Platform '{platform}' not supported"

        if platform not in self._parsed:
            return False, f"No cookies provided for {platform}"

        parsed = self._parsed[platform]
        for required in config["required_cookies"]:
            if required not in parsed:
                return False, f"Cookie '{required}' is required for {platform}"

        return True, ""

    # ─── Access ───────────────────────────────────────────────────────────────

    def is_valid(self, platform: str) -> bool:
        """Returns True if platform has valid cookies."""
        valid, _ = self.validate(platform)
        return valid

    def get_cookies(self, platform: str) -> Optional[dict]:
        """Returns parsed cookies dict for a platform, or None."""
        if not self.is_valid(platform):
            return None
        return self._parsed.get(platform)

    def get_cookie_value(self, platform: str, cookie_name: str) -> Optional[str]:
        """Returns a specific cookie value."""
        cookies = self.get_cookies(platform)
        if not cookies:
            return None
        return cookies.get(cookie_name)

    def get_session_id(self, platform: str = "instagram") -> Optional[str]:
        """Shortcut: returns sessionid for Instagram."""
        return self.get_cookie_value(platform, "sessionid")

    def get_auth_token(self) -> Optional[str]:
        """Shortcut: returns auth_token for Twitter."""
        return self.get_cookie_value("twitter", "auth_token")

    def get_li_at(self) -> Optional[str]:
        """Shortcut: returns li_at for LinkedIn."""
        return self.get_cookie_value("linkedin", "li_at")

    # ─── Formatters ───────────────────────────────────────────────────────────

    def as_requests_cookies(self, platform: str) -> dict:
        """Returns cookies dict ready to pass to requests.get(cookies=...)."""
        return self.get_cookies(platform) or {}

    def as_crawl4ai_cookies(self, platform: str) -> list:
        """Returns list of cookie dicts for Crawl4AI cookie injection."""
        cookies = self.get_cookies(platform)
        if not cookies:
            return []

        config = self.PLATFORMS.get(platform, {})
        domain = config.get("domain", "")

        return [
            {
                "name": name,
                "value": value,
                "domain": domain,
                "path": "/",
                "secure": True,
                "httpOnly": False,
            }
            for name, value in cookies.items()
        ]

    def as_cookie_header(self, platform: str) -> str:
        """Returns cookies as 'key=val; key2=val2' header string."""
        cookies = self.get_cookies(platform)
        if not cookies:
            return ""
        return "; ".join(f"{k}={v}" for k, v in cookies.items())

    # ─── Info ─────────────────────────────────────────────────────────────────

    def available_platforms(self) -> list:
        """Returns list of platforms that have valid cookies."""
        return [p for p in self.PLATFORMS if self.is_valid(p)]

    def status(self) -> dict:
        """Returns status of all platforms."""
        result = {}
        for platform in self.PLATFORMS:
            valid, error = self.validate(platform)
            result[platform] = {
                "available": valid,
                "error": error if not valid else None,
            }
        return result
