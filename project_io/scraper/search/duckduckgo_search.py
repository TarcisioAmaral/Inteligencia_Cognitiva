"""
DuckDuckGo Search — DeepSearch V2
Usa a lib duckduckgo-search (sem Selenium, sem API key)
"""

import os
import time
from typing import List, Dict, Optional


MAX_RESULTS = int(os.getenv("MAX_SEARCH_RESULTS", "50"))


class DuckDuckGoSearch:
    """
    Search via duckduckgo-search library.
    Supports text search, news search, and image search.
    """

    def search(
        self,
        query: str,
        max_results: int = 10,
        safe_search: str = "moderate",
        region: str = "wt-wt",
    ) -> List[Dict]:
        """
        Text search via DuckDuckGo.
        Returns list of {title, url, body} dicts.
        """
        try:
            from duckduckgo_search import DDGS

            with DDGS() as ddgs:
                results = list(ddgs.text(
                    query,
                    max_results=min(max_results, MAX_RESULTS),
                    safesearch=safe_search,
                    region=region,
                ))
            return results

        except Exception as e:
            print(f"[DDG] Search failed for '{query}': {e}")
            return []

    def search_news(self, query: str, max_results: int = 10) -> List[Dict]:
        """News search via DuckDuckGo."""
        try:
            from duckduckgo_search import DDGS

            with DDGS() as ddgs:
                results = list(ddgs.news(query, max_results=max_results))
            return results

        except Exception as e:
            print(f"[DDG] News search failed for '{query}': {e}")
            return []

    def search_person(
        self,
        person_name: str,
        site: Optional[str] = None,
        query_suffix: str = "",
        max_results: int = 10,
    ) -> List[Dict]:
        """
        Search for person-specific content.
        Optionally restrict to a site (e.g., 'linkedin.com/in/')
        """
        query = f'"{person_name}"'
        if site:
            query += f" site:{site}"
        if query_suffix:
            query += f" {query_suffix}"

        return self.search(query, max_results=max_results)

    def build_queries(self, person_name: str) -> List[str]:
        """Build multiple search queries for comprehensive coverage."""
        return [
            f'"{person_name}" interview',
            f'"{person_name}" podcast transcript',
            f'"{person_name}" philosophy ideas',
            f'"{person_name}" talk speech',
            f'"{person_name}" article essay',
        ]


# Singleton
_ddg: Optional[DuckDuckGoSearch] = None


def get_ddg_search() -> DuckDuckGoSearch:
    global _ddg
    if _ddg is None:
        _ddg = DuckDuckGoSearch()
    return _ddg
