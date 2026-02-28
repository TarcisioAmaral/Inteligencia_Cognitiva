"""
Search Engine Router — DeepSearch V2
DuckDuckGo (primário) → Bing HTML (secundário) → Google via Crawl4AI (terciário)
"""

import os
from typing import List, Dict, Optional


PREFERRED_ENGINE = os.getenv("PREFERRED_SEARCH_ENGINE", "duckduckgo")
FALLBACK_ENGINES = os.getenv("FALLBACK_SEARCH_ENGINES", "bing,google").split(",")
MAX_RESULTS = int(os.getenv("MAX_SEARCH_RESULTS", "50"))

# Query templates per platform
PLATFORM_QUERY_TEMPLATES = {
    "youtube":   ["{name} interview", "{name} talk speech lecture"],
    "twitter":   ["site:twitter.com {name}", "site:x.com {name}"],
    "linkedin":  ['"{name}" site:linkedin.com/in/', '"{name}" LinkedIn'],
    "instagram": ["site:instagram.com {name}", '"{name}" instagram'],
    "reddit":    ['"{name}" site:reddit.com', '"{name}" reddit'],
    "podcast":   ['"{name}" podcast episode', '"{name}" podcast transcript'],
    "medium":    ['"{name}" site:medium.com', '"{name}" site:substack.com'],
    "news":      ['"{name}" latest news interview', '"{name}" article'],
    "web":       ['"{name}" interview', '"{name}" essay philosophy'],
}


class SearchEngineRouter:
    """
    Routes search queries through multiple search engines with fallbacks.
    Uses DuckDuckGo as primary (no API, generous limits).
    """

    def __init__(self):
        from .duckduckgo_search import get_ddg_search
        from .bing_search import BingSearch

        self._ddg = get_ddg_search()
        self._bing = BingSearch()

    def search(
        self,
        query: str,
        max_results: int = 10,
        engines: Optional[List[str]] = None,
        skip_domains: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Search using cascading engine strategy.
        Returns deduplicated results from all successful engines.
        """
        engines = engines or [PREFERRED_ENGINE] + FALLBACK_ENGINES
        skip_domains = skip_domains or []
        results = []
        seen_urls = set()

        for engine in engines:
            if len(results) >= max_results:
                break
            try:
                engine_results = self._search_engine(engine, query, max_results - len(results))
                for r in engine_results:
                    url = r.get("url", r.get("href", ""))
                    if not url or url in seen_urls:
                        continue
                    if any(domain in url for domain in skip_domains):
                        continue
                    seen_urls.add(url)
                    r["url"] = url  # normalize key
                    results.append(r)
            except Exception as e:
                print(f"[SearchRouter] Engine '{engine}' failed: {e}")
                continue

        return results[:max_results]

    def _search_engine(self, engine: str, query: str, max_results: int) -> List[Dict]:
        """Execute search on a specific engine."""
        if engine == "duckduckgo":
            return self._ddg.search(query, max_results=max_results)
        elif engine == "bing":
            return self._bing.search(query, max_results=max_results)
        elif engine == "google":
            return self._search_google_crawl4ai(query, max_results)
        return []

    def _search_google_crawl4ai(self, query: str, max_results: int) -> List[Dict]:
        """Google search via Crawl4AI stealth (last resort)."""
        try:
            from extraction.content_extractor import ContentExtractor
            from urllib.parse import quote_plus

            url = f"https://www.google.com/search?q={quote_plus(query)}&num={max_results}"
            extractor = ContentExtractor()
            content = extractor.extract_with_crawl4ai(url)

            if not content:
                return []

            # Parse links from Crawl4AI markdown output
            import re
            # Extract [title](url) markdown links
            links = re.findall(r'\[([^\]]+)\]\((https?://[^\)]+)\)', content)
            results = []
            for title, link_url in links:
                if "google.com" not in link_url:
                    results.append({
                        "title": title,
                        "url": link_url,
                        "body": "",
                        "source": "google_crawl4ai",
                    })
            return results[:max_results]

        except Exception as e:
            print(f"[SearchRouter] Google Crawl4AI failed: {e}")
            return []

    def search_for_person(
        self,
        person_name: str,
        platform: str = "web",
        max_results: int = 10,
        extra_queries: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Search for person using platform-specific query templates.
        """
        templates = PLATFORM_QUERY_TEMPLATES.get(platform, PLATFORM_QUERY_TEMPLATES["web"])
        all_results = []
        seen_urls = set()

        queries = [t.replace("{name}", person_name) for t in templates]
        if extra_queries:
            queries.extend(extra_queries)

        for query in queries:
            if len(all_results) >= max_results:
                break
            results = self.search(query, max_results=max_results)
            for r in results:
                url = r.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    all_results.append(r)

        return all_results[:max_results]


# Singleton
_router: Optional[SearchEngineRouter] = None


def get_search_router() -> SearchEngineRouter:
    global _router
    if _router is None:
        _router = SearchEngineRouter()
    return _router
