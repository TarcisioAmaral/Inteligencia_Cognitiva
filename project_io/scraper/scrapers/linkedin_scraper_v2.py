"""
LinkedIn Scraper V2 — DeepSearch V2
Google/DDG queries como proxy (sem scraping direto) + Crawl4AI com li_at cookie para posts públicos
"""

import os
from typing import List, Dict, Optional


MAX_PROFILES = int(os.getenv("LINKEDIN_MAX_PROFILES", "20"))
USE_GOOGLE_PROXY = os.getenv("LINKEDIN_USE_GOOGLE_PROXY", "true").lower() == "true"


class LinkedInScraperV2:
    """
    LinkedIn scraper using Google/DDG as proxy.
    Direct LinkedIn scraping results in instant bans.
    Fallback: Crawl4AI + li_at cookie for public posts.
    """

    def __init__(self, cookie_session_manager=None):
        self._csm = cookie_session_manager

    def collect(
        self,
        person_name: str,
        linkedin_url: Optional[str] = None,
    ) -> List[Dict]:
        """
        Collect LinkedIn content for a person.
        Strategy: DDG proxy → Crawl4AI + li_at cookie → Google News
        """
        results = []

        # Strategy 1: DDG proxy (always safe)
        ddg_results = self._collect_via_ddg(person_name)
        results.extend(ddg_results)

        # Strategy 2: Crawl4AI with li_at cookie (for specific profile)
        if linkedin_url and self._has_linkedin_cookies():
            try:
                crawl_results = self._collect_via_crawl4ai(linkedin_url, person_name)
                results.extend(crawl_results)
            except Exception as e:
                print(f"[LinkedIn] Crawl4AI error: {e}")

        # Strategy 3: Google News fallback
        if not results:
            results.extend(self._collect_google_news(person_name))

        return results[:MAX_PROFILES]

    def _collect_via_ddg(self, person_name: str) -> List[Dict]:
        """Primary: DDG site:linkedin.com/in/ queries."""
        try:
            from search.duckduckgo_search import get_ddg_search
            ddg = get_ddg_search()

            queries = [
                f'"{person_name}" site:linkedin.com/in/',
                f'"{person_name}" LinkedIn profile',
            ]

            results = []
            seen_urls = set()

            for query in queries:
                raw = ddg.search(query, max_results=10)
                for r in raw:
                    url = r.get("url", "")
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)

                    results.append({
                        "title": r.get("title", f"LinkedIn — {person_name}"),
                        "url": url,
                        "content": r.get("body", ""),
                        "source": "linkedin.com",
                        "content_type": "linkedin_profile",
                        "metadata": {
                            "person_name": person_name,
                            "platform": "linkedin",
                            "collected_via": "duckduckgo_proxy",
                        },
                        "quality_score": 0,
                    })

            return results

        except Exception as e:
            print(f"[LinkedIn] DDG proxy error: {e}")
            return []

    def _collect_via_crawl4ai(self, linkedin_url: str, person_name: str) -> List[Dict]:
        """Secondary: Crawl4AI with li_at cookie for public posts."""
        try:
            from extraction.content_extractor import ContentExtractor

            li_at = self._csm.get_li_at() if self._csm else None
            if not li_at:
                return []

            cookies = [
                {"name": "li_at", "value": li_at, "domain": ".linkedin.com", "path": "/", "secure": True},
            ]

            extractor = ContentExtractor()
            content = extractor.extract_with_crawl4ai(linkedin_url, cookies=cookies)

            if not content:
                return []

            return [{
                "title": f"LinkedIn — {person_name}",
                "url": linkedin_url,
                "content": content,
                "source": "linkedin.com",
                "content_type": "linkedin_profile",
                "metadata": {
                    "person_name": person_name,
                    "platform": "linkedin",
                    "collected_via": "crawl4ai_cookie",
                },
                "quality_score": 0,
            }]

        except Exception as e:
            print(f"[LinkedIn] Crawl4AI error: {e}")
            return []

    def _collect_google_news(self, person_name: str) -> List[Dict]:
        """Fallback: DDG news search for LinkedIn mentions."""
        try:
            from search.duckduckgo_search import get_ddg_search
            ddg = get_ddg_search()
            raw = ddg.search_news(f'"{person_name}" LinkedIn', max_results=5)
            results = []
            for r in raw:
                results.append({
                    "title": r.get("title", "LinkedIn News"),
                    "url": r.get("url", ""),
                    "content": r.get("body", ""),
                    "source": "news",
                    "content_type": "news",
                    "metadata": {
                        "person_name": person_name,
                        "platform": "linkedin",
                        "collected_via": "ddg_news_fallback",
                    },
                    "quality_score": 0,
                })
            return results
        except Exception as e:
            print(f"[LinkedIn] Google News fallback error: {e}")
            return []

    def _has_linkedin_cookies(self) -> bool:
        return self._csm is not None and self._csm.is_valid("linkedin")
