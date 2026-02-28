"""
Podcast Scraper V2 — DeepSearch V2
ListenNotes API (free tier) + feedparser RSS + DDG fallback
"""

import os
from typing import List, Dict, Optional


LISTENNOTES_API_KEY = os.getenv("LISTENNOTES_API_KEY", "")


class PodcastScraperV2:
    """
    Podcast scraper:
    1. ListenNotes API free tier (10k req/mês)
    2. feedparser from discovered RSS feeds
    3. DDG "{name} podcast transcript" fallback
    """

    def collect(
        self,
        person_name: str,
        max_episodes: int = 20,
    ) -> List[Dict]:
        """Collect podcast episodes featuring a person."""
        results = []

        # Strategy 1: ListenNotes
        if LISTENNOTES_API_KEY:
            try:
                ln_results = self._collect_listennotes(person_name, max_episodes)
                results.extend(ln_results)
            except Exception as e:
                print(f"[Podcast] ListenNotes error: {e}")

        # Strategy 2: RSS feeds via DDG discovery
        if len(results) < max_episodes:
            try:
                rss_results = self._collect_rss(person_name, max_episodes - len(results))
                results.extend(rss_results)
            except Exception as e:
                print(f"[Podcast] RSS error: {e}")

        # Strategy 3: DDG fallback
        if not results:
            results.extend(self._collect_ddg(person_name, max_episodes))

        return results[:max_episodes]

    def _collect_listennotes(self, person_name: str, max_results: int) -> List[Dict]:
        """Search via ListenNotes API."""
        try:
            import requests

            resp = requests.get(
                "https://listen-api.listennotes.com/api/v2/search",
                headers={"X-ListenAPI-Key": LISTENNOTES_API_KEY},
                params={
                    "q": person_name,
                    "type": "episode",
                    "only_in": "title,description",
                    "page_size": min(max_results, 10),
                    "language": "Any",
                },
                timeout=15,
            )

            if resp.status_code != 200:
                return []

            data = resp.json()
            episodes = data.get("results", [])
            results = []

            for ep in episodes:
                title = ep.get("title_original", ep.get("title", ""))
                description = ep.get("description_original", ep.get("description", ""))
                audio_url = ep.get("audio", "")
                listen_url = ep.get("listennotes_url", "")
                pub_date = ep.get("pub_date_ms")

                podcast_info = ep.get("podcast", {})
                podcast_name = podcast_info.get("title_original", podcast_info.get("title", "Unknown Podcast"))

                content = f"Podcast: {podcast_name}\nEpisode: {title}\n\nDescription: {description}"

                results.append({
                    "title": f"{podcast_name} — {title}",
                    "url": listen_url or audio_url,
                    "content": content,
                    "source": "podcast",
                    "content_type": "podcast",
                    "metadata": {
                        "podcast_name": podcast_name,
                        "episode_title": title,
                        "person_name": person_name,
                        "platform": "podcast",
                        "collected_via": "listennotes",
                        "published_at": pub_date,
                    },
                    "quality_score": 0,
                })

            return results

        except Exception as e:
            print(f"[Podcast] ListenNotes error: {e}")
            return []

    def _collect_rss(self, person_name: str, max_results: int) -> List[Dict]:
        """Discover and parse RSS feeds mentioning the person."""
        try:
            import feedparser
            from search.duckduckgo_search import get_ddg_search

            # Discover RSS feeds via DDG
            ddg = get_ddg_search()
            search_results = ddg.search(
                f'"{person_name}" podcast RSS feed site:anchor.fm OR site:buzzsprout.com OR "rss"',
                max_results=10,
            )

            rss_urls = []
            for r in search_results:
                url = r.get("url", "")
                if "rss" in url.lower() or "feed" in url.lower() or "anchor.fm" in url:
                    rss_urls.append(url)

            results = []
            for feed_url in rss_urls[:5]:
                try:
                    feed = feedparser.parse(feed_url)
                    for entry in feed.entries[:max_results]:
                        title = entry.get("title", "")
                        summary = entry.get("summary", entry.get("description", ""))
                        link = entry.get("link", feed_url)
                        published = entry.get("published", "")

                        # Only include if person is mentioned
                        if person_name.lower() not in (title + summary).lower():
                            continue

                        content = f"Podcast Episode: {title}\n\n{summary}"
                        podcast_name = feed.feed.get("title", "Unknown Podcast")

                        results.append({
                            "title": f"{podcast_name} — {title}",
                            "url": link,
                            "content": content,
                            "source": "podcast",
                            "content_type": "podcast",
                            "metadata": {
                                "podcast_name": podcast_name,
                                "person_name": person_name,
                                "platform": "podcast",
                                "collected_via": "rss_feedparser",
                                "published_at": published,
                            },
                            "quality_score": 0,
                        })

                        if len(results) >= max_results:
                            break

                except Exception:
                    continue

            return results

        except Exception as e:
            print(f"[Podcast] RSS error: {e}")
            return []

    def _collect_ddg(self, person_name: str, max_results: int) -> List[Dict]:
        """Fallback: DDG search for podcast transcripts."""
        try:
            from search.duckduckgo_search import get_ddg_search
            ddg = get_ddg_search()
            query = f'"{person_name}" podcast episode transcript'
            raw = ddg.search(query, max_results=max_results)
            results = []
            for r in raw:
                results.append({
                    "title": r.get("title", "Podcast Episode"),
                    "url": r.get("url", ""),
                    "content": r.get("body", ""),
                    "source": "podcast",
                    "content_type": "podcast",
                    "metadata": {
                        "person_name": person_name,
                        "platform": "podcast",
                        "collected_via": "duckduckgo_fallback",
                    },
                    "quality_score": 0,
                })
            return results
        except Exception as e:
            print(f"[Podcast] DDG fallback error: {e}")
            return []
