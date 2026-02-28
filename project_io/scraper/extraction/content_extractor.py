"""
Content Extractor — DeepSearch V2
Extração de conteúdo via Crawl4AI (primário) + trafilatura (fallback) + requests+BeautifulSoup (último)
"""

import os
import re
from typing import Optional
from urllib.parse import urlparse


MIN_CONTENT_LENGTH = int(os.getenv("MIN_CONTENT_LENGTH", "200"))


class ContentExtractor:
    """
    Multi-strategy content extractor.
    Strategy priority: Crawl4AI → trafilatura → requests+BeautifulSoup
    """

    def __init__(self, use_crawl4ai: bool = None, headless: bool = True):
        self.use_crawl4ai = use_crawl4ai if use_crawl4ai is not None else (
            os.getenv("USE_CRAWL4AI", "true").lower() == "true"
        )
        self.headless = headless

    # ─── Primary: Crawl4AI ────────────────────────────────────────────────────

    def extract_with_crawl4ai(
        self,
        url: str,
        cookies: Optional[list] = None,
        timeout: int = 30,
    ) -> Optional[str]:
        """
        Extract content using Crawl4AI.
        Supports JS rendering and cookie injection.
        """
        try:
            import asyncio
            return asyncio.run(self._crawl4ai_async(url, cookies, timeout))
        except Exception as e:
            print(f"[ContentExtractor] Crawl4AI failed for {url}: {e}")
            return None

    async def _crawl4ai_async(self, url: str, cookies: Optional[list], timeout: int) -> Optional[str]:
        try:
            from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

            browser_cfg = BrowserConfig(
                headless=self.headless,
                browser_type="chromium",
            )
            run_cfg = CrawlerRunConfig(
                page_timeout=timeout * 1000,
                cookies=cookies or [],
                wait_until="domcontentloaded",
            )

            async with AsyncWebCrawler(config=browser_cfg) as crawler:
                result = await crawler.arun(url=url, config=run_cfg)

                if result.success and result.markdown:
                    content = result.markdown.strip()
                    if len(content) >= MIN_CONTENT_LENGTH:
                        return self._clean_content(content)
                return None
        except ImportError:
            print("[ContentExtractor] crawl4ai not installed, skipping")
            return None

    # ─── Fallback 1: trafilatura ──────────────────────────────────────────────

    def extract_with_trafilatura(self, url: str) -> Optional[str]:
        """Extract content using trafilatura (article extractor)."""
        try:
            import trafilatura
            import httpx

            # Download page
            resp = httpx.get(
                url,
                headers={"User-Agent": "Mozilla/5.0 (compatible; DeepSearch/2.0)"},
                follow_redirects=True,
                timeout=20,
            )
            resp.raise_for_status()

            content = trafilatura.extract(
                resp.text,
                include_comments=False,
                include_tables=False,
                no_fallback=False,
                favor_recall=True,
            )

            if content and len(content) >= MIN_CONTENT_LENGTH:
                return self._clean_content(content)
            return None

        except Exception as e:
            print(f"[ContentExtractor] trafilatura failed for {url}: {e}")
            return None

    # ─── Fallback 2: requests + BeautifulSoup ─────────────────────────────────

    def extract_with_bs4(self, url: str) -> Optional[str]:
        """Extract content using BeautifulSoup (last resort)."""
        try:
            import requests
            from bs4 import BeautifulSoup

            resp = requests.get(
                url,
                headers={"User-Agent": "Mozilla/5.0 (compatible; DeepSearch/2.0)"},
                timeout=15,
                allow_redirects=True,
            )
            resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "lxml")

            # Remove noise
            for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
                tag.decompose()

            # Try article content first
            for selector in ["article", "main", ".content", ".post-content", ".entry-content"]:
                element = soup.select_one(selector)
                if element:
                    text = element.get_text(separator="\n", strip=True)
                    if len(text) >= MIN_CONTENT_LENGTH:
                        return self._clean_content(text)

            # Fallback to body
            body = soup.find("body")
            if body:
                text = body.get_text(separator="\n", strip=True)
                return self._clean_content(text)

            return None

        except Exception as e:
            print(f"[ContentExtractor] BS4 failed for {url}: {e}")
            return None

    # ─── Main entry point ─────────────────────────────────────────────────────

    def extract(
        self,
        url: str,
        cookies: Optional[list] = None,
        force_crawl4ai: bool = False,
    ) -> Optional[str]:
        """
        Extract content using strategy cascade.
        Returns first successful result >= MIN_CONTENT_LENGTH chars.
        """
        # 1. Crawl4AI (JS rendering, anti-detection)
        if self.use_crawl4ai or force_crawl4ai:
            content = self.extract_with_crawl4ai(url, cookies=cookies)
            if content:
                return content

        # 2. trafilatura (fast, no browser)
        fallback_strategy = os.getenv("CRAWL4AI_FALLBACK", "trafilatura")
        if fallback_strategy == "trafilatura":
            content = self.extract_with_trafilatura(url)
            if content:
                return content

        # 3. requests + BeautifulSoup
        content = self.extract_with_bs4(url)
        return content

    # ─── Utilities ────────────────────────────────────────────────────────────

    def _clean_content(self, text: str) -> str:
        """Remove noise from extracted text."""
        # Collapse whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r" {2,}", " ", text)
        # Remove common boilerplate patterns
        noise = [
            r"(?i)cookie policy.*?\n",
            r"(?i)privacy policy.*?\n",
            r"(?i)all rights reserved.*?\n",
            r"(?i)subscribe.*?newsletter.*?\n",
        ]
        for pat in noise:
            text = re.sub(pat, "", text)
        return text.strip()

    @staticmethod
    def domain_from_url(url: str) -> str:
        try:
            return urlparse(url).netloc.replace("www.", "")
        except Exception:
            return "unknown"


# Singleton
_extractor: Optional[ContentExtractor] = None


def get_content_extractor() -> ContentExtractor:
    global _extractor
    if _extractor is None:
        _extractor = ContentExtractor()
    return _extractor
