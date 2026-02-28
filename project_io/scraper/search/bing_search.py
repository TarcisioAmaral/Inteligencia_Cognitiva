"""
Bing Search — DeepSearch V2
HTML scraping do Bing como fallback (sem API key)
"""

import os
import re
import time
from typing import List, Dict
from urllib.parse import quote_plus


class BingSearch:
    """
    Bing search via HTML scraping.
    Used as secondary fallback after DuckDuckGo.
    """

    BASE_URL = "https://www.bing.com/search"
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/121.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }

    def search(self, query: str, max_results: int = 10) -> List[Dict]:
        """Search Bing and return results as list of {title, url, snippet}."""
        try:
            import requests
            from bs4 import BeautifulSoup

            results = []
            seen_urls = set()
            page = 1

            while len(results) < max_results:
                offset = (page - 1) * 10
                url = f"{self.BASE_URL}?q={quote_plus(query)}&first={offset}"

                resp = requests.get(url, headers=self.HEADERS, timeout=15)
                if resp.status_code != 200:
                    break

                soup = BeautifulSoup(resp.text, "lxml")
                items = soup.select("li.b_algo")

                if not items:
                    break

                for item in items:
                    try:
                        a_tag = item.select_one("h2 a")
                        if not a_tag:
                            continue

                        href = a_tag.get("href", "")
                        title = a_tag.get_text(strip=True)

                        if not href or href in seen_urls:
                            continue

                        # Skip Bing internal/ad links
                        if "bing.com" in href or not href.startswith("http"):
                            continue

                        seen_urls.add(href)

                        snippet_el = item.select_one("p.b_lineclamp2, p.b_lineclamp4, .b_caption p")
                        snippet = snippet_el.get_text(strip=True) if snippet_el else ""

                        results.append({
                            "title": title,
                            "url": href,
                            "body": snippet,
                            "source": "bing",
                        })

                        if len(results) >= max_results:
                            break

                    except Exception:
                        continue

                page += 1
                time.sleep(1)  # polite delay between pages

            return results

        except Exception as e:
            print(f"[BingSearch] Failed for '{query}': {e}")
            return []

    def search_person(self, person_name: str, site: str = None, max_results: int = 10) -> List[Dict]:
        """Search for person, optionally restricted to a site."""
        query = f'"{person_name}"'
        if site:
            query += f" site:{site}"
        return self.search(query, max_results=max_results)
