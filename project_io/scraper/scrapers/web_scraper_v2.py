"""
Web Scraper V2 — DeepSearch V2
Crawl4AI para extração genérica de artigos, blogs, Medium, Substack
"""

import os
from typing import List, Dict, Optional


MIN_CONTENT_LENGTH = int(os.getenv("MIN_CONTENT_LENGTH", "200"))

# Domains to skip (handled by dedicated scrapers)
SKIP_DOMAINS = {
    "youtube.com", "youtu.be",
    "twitter.com", "x.com",
    "instagram.com",
    "linkedin.com",
    "reddit.com",
    "facebook.com",
    "tiktok.com",
}


class WebScraperV2:
    """
    Generic web scraper for articles, blogs, Medium, Substack.
    Uses SearchEngineRouter + ContentExtractor.
    """

    def collect(
        self,
        person_name: str,
        max_results: int = 20,
        extra_queries: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Search web for person content and extract full text.
        """
        from search.search_engine_router import get_search_router
        from extraction.content_extractor import get_content_extractor

        router = get_search_router()
        extractor = get_content_extractor()

        # Search queries
        queries = [
            f'"{person_name}" interview',
            f'"{person_name}" essay philosophy',
            f'"{person_name}" site:medium.com',
            f'"{person_name}" site:substack.com',
        ]
        if extra_queries:
            queries.extend(extra_queries)

        results = []
        seen_urls = set()

        for query in queries:
            if len(results) >= max_results:
                break

            search_hits = router.search(query, max_results=10, skip_domains=list(SKIP_DOMAINS))

            for hit in search_hits:
                if len(results) >= max_results:
                    break

                url = hit.get("url", "")
                if not url or url in seen_urls:
                    continue

                # Skip unwanted domains
                domain = url.split("/")[2].replace("www.", "") if "://" in url else ""
                if any(skip in domain for skip in SKIP_DOMAINS):
                    continue

                seen_urls.add(url)

                # Extract full content
                content = extractor.extract(url)
                if not content or len(content) < MIN_CONTENT_LENGTH:
                    print(f"[Web] Skipping (low content): {url[:60]}")
                    continue

                results.append({
                    "title": hit.get("title", "Article"),
                    "url": url,
                    "content": content,
                    "source": domain,
                    "content_type": self._detect_type(url, hit.get("title", "")),
                    "metadata": {
                        "person_name": person_name,
                        "platform": "web",
                        "search_query": query,
                        "collected_via": "crawl4ai",
                    },
                    "quality_score": 0,
                })
                print(f"[Web] Extracted: {hit.get('title', url)[:60]} ({len(content)} chars)")

        return results

    def _detect_type(self, url: str, title: str) -> str:
        url_l = url.lower()
        title_l = title.lower()
        if "medium.com" in url_l or "substack.com" in url_l:
            return "article"
        if "podcast" in url_l or "podcast" in title_l:
            return "podcast"
        if "interview" in title_l:
            return "interview"
        if "news" in url_l or "blog" in url_l:
            return "article"
        return "article"
