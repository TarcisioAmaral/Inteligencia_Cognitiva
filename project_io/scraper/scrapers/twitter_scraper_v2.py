"""
Twitter Scraper V2 — DeepSearch V2
twikit com cookies de sessão + Nitter fallback + DDG fallback
"""

import os
import time
import asyncio
from typing import List, Dict, Optional


MAX_TWEETS = int(os.getenv("TWITTER_MAX_TWEETS", "150"))
COOKIES_FILE = os.getenv("TWITTER_COOKIES_FILE", "secrets/twitter_cookies.json")


class TwitterScraperV2:
    """
    Twitter/X scraper via twikit (uses session cookies).
    No paid API needed.
    Fallback chain: twikit → Nitter → DuckDuckGo site:twitter.com
    """

    def __init__(self, cookie_session_manager=None):
        self._csm = cookie_session_manager
        self._client = None

    def collect(
        self,
        person_name: str,
        twitter_handle: Optional[str] = None,
        max_tweets: int = None,
    ) -> List[Dict]:
        """
        Collect tweets about a person.
        Returns list of content dicts.
        """
        max_tweets = max_tweets or MAX_TWEETS

        # Try twikit first
        if self._has_twitter_cookies():
            try:
                results = asyncio.run(self._collect_twikit(person_name, twitter_handle, max_tweets))
                if results:
                    return results
            except Exception as e:
                print(f"[Twitter] twikit error: {e}")

        # Fallback: Nitter scraping
        try:
            results = self._collect_nitter(person_name, twitter_handle, max_tweets)
            if results:
                return results
        except Exception as e:
            print(f"[Twitter] Nitter fallback error: {e}")

        # Last resort: DuckDuckGo
        return self._collect_ddg(person_name, twitter_handle)

    def _has_twitter_cookies(self) -> bool:
        """Check if Twitter cookies are available."""
        if self._csm and self._csm.is_valid("twitter"):
            return True
        # Check file-based cookies
        return os.path.exists(COOKIES_FILE)

    async def _collect_twikit(
        self,
        person_name: str,
        handle: Optional[str],
        max_tweets: int,
    ) -> List[Dict]:
        """Collect tweets via twikit."""
        try:
            import twikit

            client = twikit.Client("en-US")

            # Load cookies from CookieSessionManager or file
            if self._csm and self._csm.is_valid("twitter"):
                cookies = self._csm.as_requests_cookies("twitter")
                client.set_cookies(cookies)
            elif os.path.exists(COOKIES_FILE):
                client.load_cookies(COOKIES_FILE)
            else:
                return []

            query = f'"{person_name}"'
            if handle:
                handle_clean = handle.lstrip("@")
                query = f"from:{handle_clean}"

            tweets = await client.search_tweet(query, "Latest", count=min(max_tweets, 100))
            results = []

            for tweet in tweets:
                try:
                    results.append(self._format_tweet(tweet, person_name, "twikit"))
                except Exception:
                    continue

            return results

        except ImportError:
            print("[Twitter] twikit not installed")
            return []

    def _collect_nitter(
        self,
        person_name: str,
        handle: Optional[str],
        max_tweets: int,
    ) -> List[Dict]:
        """Collect tweets via Nitter public instances."""
        try:
            import requests
            from bs4 import BeautifulSoup

            # List of known Nitter instances
            nitter_instances = [
                "https://nitter.privacydev.net",
                "https://nitter.net",
                "https://nitter.it",
            ]

            results = []
            for instance in nitter_instances:
                try:
                    if handle:
                        url = f"{instance}/{handle.lstrip('@')}"
                    else:
                        url = f"{instance}/search?q={person_name.replace(' ', '+')}&f=tweets"

                    resp = requests.get(
                        url,
                        headers={"User-Agent": "Mozilla/5.0 (compatible; DeepSearch/2.0)"},
                        timeout=15,
                    )

                    if resp.status_code != 200:
                        continue

                    soup = BeautifulSoup(resp.text, "lxml")
                    tweet_divs = soup.select(".timeline-item")

                    for div in tweet_divs[:max_tweets]:
                        try:
                            text_el = div.select_one(".tweet-content")
                            date_el = div.select_one(".tweet-date a")
                            link_el = div.select_one(".tweet-link")

                            text = text_el.get_text(strip=True) if text_el else ""
                            tweet_url = ""
                            if link_el and link_el.get("href"):
                                href = link_el["href"]
                                tweet_url = href if href.startswith("http") else f"https://twitter.com{href}"

                            if not text:
                                continue

                            results.append({
                                "title": f"Tweet — {person_name}",
                                "url": tweet_url,
                                "content": text,
                                "source": "twitter.com",
                                "content_type": "tweet",
                                "metadata": {
                                    "person_name": person_name,
                                    "platform": "twitter",
                                    "collected_via": "nitter",
                                },
                                "quality_score": 0,
                            })
                        except Exception:
                            continue

                    if results:
                        print(f"[Twitter] Nitter ({instance}) returned {len(results)} tweets")
                        return results

                except Exception:
                    continue

            return results

        except Exception as e:
            print(f"[Twitter] Nitter error: {e}")
            return []

    def _collect_ddg(self, person_name: str, handle: Optional[str]) -> List[Dict]:
        """Last resort: DDG site:twitter.com search."""
        try:
            from search.duckduckgo_search import get_ddg_search

            ddg = get_ddg_search()
            query = f'"{person_name}" site:twitter.com'
            if handle:
                query = f'site:twitter.com/{handle.lstrip("@")}'

            raw = ddg.search(query, max_results=20)
            results = []
            for r in raw:
                url = r.get("url", "")
                if "twitter.com" not in url and "x.com" not in url:
                    continue
                results.append({
                    "title": r.get("title", "Tweet"),
                    "url": url,
                    "content": r.get("body", ""),
                    "source": "twitter.com",
                    "content_type": "tweet",
                    "metadata": {
                        "person_name": person_name,
                        "platform": "twitter",
                        "collected_via": "duckduckgo_fallback",
                    },
                    "quality_score": 0,
                })
            return results

        except Exception as e:
            print(f"[Twitter] DDG fallback error: {e}")
            return []

    def _format_tweet(self, tweet, person_name: str, via: str) -> Dict:
        """Format a twikit tweet object into content dict."""
        return {
            "title": f"Tweet @{getattr(tweet.user, 'screen_name', 'unknown')} — {getattr(tweet, 'created_at', '')}",
            "url": f"https://twitter.com/{getattr(tweet.user, 'screen_name', 'x')}/status/{tweet.id}",
            "content": tweet.text,
            "source": "twitter.com",
            "content_type": "tweet",
            "metadata": {
                "tweet_id": tweet.id,
                "person_name": person_name,
                "platform": "twitter",
                "collected_via": via,
                "likes": getattr(tweet, "favorite_count", 0),
                "retweets": getattr(tweet, "retweet_count", 0),
            },
            "quality_score": 0,
        }
